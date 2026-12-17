"""Xiaomi QR pairing, adapted from Piotr Machowski's Xiaomi-cloud-tokens-extractor.
Copyright (c) 2020 Piotr Machowski. MIT; see LICENSE.xiaomi-cloud.
Only used for interactive pairing. No account session is serialized.
"""

import base64
import hashlib
import json
import os
import random
import time
from urllib.parse import urlsplit

import requests
from Crypto.Cipher import ARC4


def trusted(url):
    u = urlsplit(url)
    if u.scheme != "https" or not u.hostname or not u.hostname.endswith((".xiaomi.com", ".mi.com")):
        raise ValueError("Unexpected sign-in URL")
    return url


class XiaomiCloudConnector:
    def __init__(self):
        self._agent = self.generate_agent()

        self._session = requests.session()
        self._ssecurity = None
        self.userId = None
        self._serviceToken = None

    def get_homes(self, country):
        url = self.get_api_url(country) + "/v2/homeroom/gethome"
        params = {
            "data": '{"fg": true, "fetch_share": true, "fetch_share_dev": true, "limit": 300, "app_ver": 7}'
        }
        return self.execute_api_call_encrypted(url, params)

    def get_devices(self, country, home_id, owner_id):
        url = self.get_api_url(country) + "/v2/home/home_device_list"
        params = {
            "data": '{"home_owner": '
            + str(owner_id)
            + ',"home_id": '
            + str(home_id)
            + ',  "limit": 200,  "get_split_device": true, "support_smart_home": true}'
        }
        return self.execute_api_call_encrypted(url, params)

    def execute_api_call_encrypted(self, url, params):
        headers = {
            "Accept-Encoding": "identity",
            "User-Agent": self._agent,
            "Content-Type": "application/x-www-form-urlencoded",
            "x-xiaomi-protocal-flag-cli": "PROTOCAL-HTTP2",
            "MIOT-ENCRYPT-ALGORITHM": "ENCRYPT-RC4",
        }
        cookies = {
            "userId": str(self.userId),
            "yetAnotherServiceToken": str(self._serviceToken),
            "serviceToken": str(self._serviceToken),
            "locale": "en_GB",
            "timezone": "GMT+02:00",
            "is_daylight": "1",
            "dst_offset": "3600000",
            "channel": "MI_APP_STORE",
        }
        millis = round(time.time() * 1000)
        nonce = self.generate_nonce(millis)
        signed_nonce = self.signed_nonce(nonce)
        fields = self.generate_enc_params(url, "POST", signed_nonce, nonce, params, self._ssecurity)
        response = self._session.post(
            url, headers=headers, cookies=cookies, params=fields, timeout=12, allow_redirects=False
        )
        if response.status_code == 200:
            decoded = self.decrypt_rc4(self.signed_nonce(fields["_nonce"]), response.text)
            return json.loads(decoded)
        return None

    @staticmethod
    def get_api_url(country):
        return "https://" + ("" if country == "cn" else (country + ".")) + "api.io.mi.com/app"

    def signed_nonce(self, nonce):
        hash_object = hashlib.sha256(base64.b64decode(self._ssecurity) + base64.b64decode(nonce))
        return base64.b64encode(hash_object.digest()).decode("utf-8")

    @staticmethod
    def generate_nonce(millis):
        nonce_bytes = os.urandom(8) + (int(millis / 60000)).to_bytes(4, byteorder="big")
        return base64.b64encode(nonce_bytes).decode()

    @staticmethod
    def generate_agent():
        agent_id = "".join(map(lambda i: chr(i), [random.randint(65, 69) for _ in range(13)]))
        random_text = "".join(map(lambda i: chr(i), [random.randint(97, 122) for _ in range(18)]))
        return f"{random_text}-{agent_id} APP/com.xiaomi.mihome APPV/10.5.201"

    @staticmethod
    def generate_enc_signature(url, method, signed_nonce, params):
        signature_params = [str(method).upper(), url.split("com")[1].replace("/app/", "/")]
        for k, v in params.items():
            signature_params.append(f"{k}={v}")
        signature_params.append(signed_nonce)
        signature_string = "&".join(signature_params)
        return base64.b64encode(hashlib.sha1(signature_string.encode("utf-8")).digest()).decode()

    @staticmethod
    def generate_enc_params(url, method, signed_nonce, nonce, params, ssecurity):
        params["rc4_hash__"] = XiaomiCloudConnector.generate_enc_signature(
            url, method, signed_nonce, params
        )
        for k, v in params.items():
            params[k] = XiaomiCloudConnector.encrypt_rc4(signed_nonce, v)
        params.update(
            {
                "signature": XiaomiCloudConnector.generate_enc_signature(
                    url, method, signed_nonce, params
                ),
                "ssecurity": ssecurity,
                "_nonce": nonce,
            }
        )
        return params

    @staticmethod
    def to_json(response_text):
        return json.loads(response_text.replace("&&&START&&&", ""))

    @staticmethod
    def encrypt_rc4(password, payload):
        r = ARC4.new(base64.b64decode(password))
        r.encrypt(bytes(1024))
        return base64.b64encode(r.encrypt(payload.encode())).decode()

    @staticmethod
    def decrypt_rc4(password, payload):
        r = ARC4.new(base64.b64decode(password))
        r.encrypt(bytes(1024))
        return r.encrypt(base64.b64decode(payload))

    def prepare(self):
        url = "https://account.xiaomi.com/longPolling/loginUrl"
        data = {
            "_qrsize": "480",
            "qs": "%3Fsid%3Dxiaomiio%26_json%3Dtrue",
            "callback": "https://sts.api.io.mi.com/sts",
            "_hasLogo": "false",
            "sid": "xiaomiio",
            "serviceParam": "",
            "_locale": "en_GB",
            "_dc": str(int(time.time() * 1000)),
        }

        response = self._session.get(url, params=data, timeout=12)

        if response.status_code == 200:
            response_data = self.to_json(response.text)
            if "qr" in response_data:
                self._qr_image_url = response_data["qr"]
                self._long_polling_url = response_data["lp"]
                self._timeout = response_data["timeout"]
                return True
        return False

    def image(self):
        if not self.prepare():
            raise ValueError()
        r = self._session.get(trusted(self._qr_image_url), timeout=12)
        r.raise_for_status()
        return r.content

    def authorize(self, stop):
        deadline = time.monotonic() + min(180, float(self._timeout))
        while time.monotonic() < deadline and not stop.is_set():
            try:
                r = self._session.get(trusted(self._long_polling_url), timeout=10)
            except requests.Timeout:
                continue
            if r.status_code != 200:
                stop.wait(1)
                continue
            data = self.to_json(r.text)
            if stop.is_set():
                return False
            self.userId = data["userId"]
            self._ssecurity = data["ssecurity"]
            result = self._session.get(trusted(data["location"]), timeout=12)
            result.raise_for_status()
            self._serviceToken = result.cookies["serviceToken"]
            return True
        return False

    def purifiers(self, stop):
        seen = set()
        for home in self.get_homes("cn")["result"]["homelist"]:
            if stop.is_set():
                return
            devices = self.get_devices("cn", home["id"], self.userId)["result"]["device_info"]
            for d in devices or []:
                if (
                    d.get("model") != "zhimi.airpurifier.m1"
                    or not d.get("token")
                    or not d.get("mac")
                ):
                    continue
                if d["mac"] in seen:
                    continue
                seen.add(d["mac"])
                yield (
                    d.get("name") or "小米空气净化器 2",
                    d.get("localip") or "",
                    d["mac"],
                    d["token"],
                )
