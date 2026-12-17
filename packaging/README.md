# 构建 Windows x64 发行包

在仓库根目录使用 Windows 11 x64、PowerShell 7 和 CPython 3.14 x64。请从干净的源码副本构建。构建会替换 dist 下同名的生成目录和 ZIP。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt pyinstaller==6.22.3
.\.venv\Scripts\python.exe -m unittest -v
.\packaging\build.ps1
```

发布 dist 下的 ZIP 和同名 .sha256 文件。发布前从 ZIP 完整解压到独立目录，在未绑定的环境检查首次连接窗口。不要上传本机的 AppData、登录二维码或调试日志。
