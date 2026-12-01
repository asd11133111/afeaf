# -*- coding: utf-8 -*-
"""
OTAAgent 电脑端控制台 v2.0 — USB 直连版
- 内置两个配置文件（自动生成，无需手动下载/导入 Filza）
- USB 数据线：通过 pymobiledevice3 端口转发直连手机 OTAAgent(9488)，不依赖 Wi-Fi
- Wi-Fi 模式：保留为备选
- 一键：检查连接 -> 推送 plist -> 查询状态
"""
import os
import sys
import uuid
import subprocess
import shutil
import urllib.request
import webbrowser
import threading
import http.server
import socketserver
import socket
import time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
os.makedirs(OUT, exist_ok=True)

PHONE_PORT = 9488
USB_LOCAL_PORT = 19488
PC_PORT = 8848

DELAY_TEMPLATE = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>PayloadContent</key>
  <array>
    <dict>
      <key>PayloadDescription</key><string>Configures restrictions</string>
      <key>PayloadDisplayName</key><string>Restrictions</string>
      <key>PayloadIdentifier</key><string>__UUID1__</string>
      <key>PayloadType</key><string>com.apple.applicationaccess</string>
      <key>PayloadUUID</key><string>__UUID1__</string>
      <key>PayloadVersion</key><integer>1</integer>
      <key>allowUIConfigurationProfileInstallation</key><true/>
      <key>allowEraseContentAndSettings</key><true/>
      <key>allowFindMyDevice</key><true/>
      <key>enforcedSoftwareUpdateDelay</key><integer>90</integer>
      <key>forceDelayedSoftwareUpdates</key><true/>
      <key>ratingRegion</key><string>us</string>
    </dict>
  </array>
  <key>PayloadDescription</key><string>Delay updates for 90 days</string>
  <key>PayloadDisplayName</key><string>OTA Delay - 90 Days</string>
  <key>PayloadIdentifier</key><string>DhinakGOTADelay</string>
  <key>PayloadOrganization</key><string>Delay OTA Toolkit</string>
  <key>PayloadRemovalDisallowed</key><false/>
  <key>PayloadType</key><string>Configuration</string>
  <key>PayloadUUID</key><string>__UUID2__</string>
  <key>PayloadVersion</key><integer>1</integer>
</dict>
</plist>"""

ASUP_URL = "https://mesu.apple.com/assets/tvOS15DeveloperSeed"
ASUP_XML = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>MobileAssetAssetAudience</key><string>c724cb61-e974-42d3-a911-ffd4dce11eda</string>
  <key>MobileAssetSUAllowOSVersionChange</key><false/>
  <key>MobileAssetSUAllowSameVersionFullReplacement</key><false/>
  <key>MobileAssetServerURL-com.apple.MobileAsset.SoftwareUpdate</key><string>__URL__</string>
  <key>MobileAssetServerURL-com.apple.MobileAsset.MobileSoftwareUpdate.UpdateBrain</key><string>__URL__</string>
  <key>MobileAssetServerURL-com.apple.MobileAsset.RecoveryOSUpdate</key><string>__URL__</string>
  <key>MobileAssetServerURL-com.apple.MobileAsset.RecoveryOSUpdateBrain</key><string>__URL__</string>
</dict></plist>""".replace("__URL__", ASUP_URL)

PAGE = """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>OTAAgent 电脑端 · USB 直连版</title>
<style>
body{font-family:-apple-system,"Microsoft YaHei",sans-serif;max-width:840px;margin:0 auto;padding:24px;color:#222;line-height:1.65}
h1{font-size:21px} h2{font-size:16px;margin-top:26px;border-bottom:1px solid #eee;padding-bottom:6px}
button{font-size:14px;padding:9px 16px;margin:4px 4px 4px 0;cursor:pointer;border:1px solid #ccc;background:#fff;border-radius:5px}
button.primary{background:#1677ff;color:#fff;border-color:#1677ff}
button:hover{opacity:.85}
code{background:#f4f4f4;padding:2px 6px;border-radius:4px;font-size:13px}
input{font-size:14px;padding:7px 9px;width:180px;border:1px solid #ccc;border-radius:4px}
#log{background:#1e1e1e;color:#d6d6d6;padding:14px;border-radius:8px;min-height:260px;white-space:pre-wrap;font-size:12px;font-family:Consolas,monospace}
.note{background:#e8f4ff;padding:11px 14px;border-radius:6px;border-left:4px solid #1677ff;margin:12px 0}
.warn{background:#fff8e1;padding:11px 14px;border-radius:6px;border-left:4px solid #f5a623;margin:12px 0}
.ok{color:#0a8f3c;font-weight:bold} .bad{color:#d32f2f;font-weight:bold}
</style></head><body>
<h1>OTAAgent 电脑端控制台 v2.0（USB 直连）</h1>
<div class="note">配置文件已内置，软件启动时自动生成。手机只需装一次 OTAAgent（TrollStore 签名），之后用数据线连接即可推送，不需要 Wi-Fi、不需要 Filza、不需要手输 IP。</div>

<h2>0. 准备（仅一次）</h2>
<ol>
<li>安装依赖：命令行运行 <code>pip install pymobiledevice3</code>（Windows 还需装 iTunes 以提供 Apple 驱动）。</li>
<li>手机用 TrollStore 安装 <code>OTAAgent.tipa</code>，打开 App 并保持在前台，屏幕会显示服务已启动。</li>
<li>用数据线连接手机与电脑，iPhone 上点「信任此电脑」。</li>
</ol>

<h2>1. USB 连接</h2>
<button onclick="dev()">检测 USB 设备</button>
<button onclick="fwd()">启动数据线通道</button>
<button onclick="stopfwd()">关闭通道</button>
<div id="usbinfo"></div>

<h2>2. 一键推送（核心按钮）</h2>
<button class="primary" onclick="allinone()">生成文件 + 推送 plist + 查状态</button>
<div class="warn">此按钮依次执行：确保文件已生成 → 启动数据线通道 → 推送 <code>com.apple.MobileAsset.plist</code> → 查询写入状态。全程数据线完成。</div>

<h2>3. 单独操作</h2>
<button onclick="act('/api/generate')">仅生成文件</button>
<button onclick="act('/api/push')">仅推送 plist</button>
<button onclick="act('/api/status')">查询状态</button>
<button onclick="act('/api/remove')">删除 plist（复原）</button>

<h2>4. 描述文件（需手机 Safari）</h2>
<p>90 天延迟描述文件仍需手机 Safari 打开 <code id="lanurl"></code> 下载安装（这是 iOS 唯一合法入口，无法用 USB 静默安装）。或用 iMazing 通过 USB 推送。</p>

<h2>5. 升级后清理</h2>
<p>推送成功后重启手机 → 设置 → 通用 → 软件更新。若出现 18.7.8，升级完成后：点「删除 plist」→ 删除描述文件 → 关闭监督 → 关闭自动更新。</p>

<h2>日志</h2>
<div id="log"></div>
<script>
function log(s){document.getElementById('log').textContent+=s+'\\n';document.getElementById('log').scrollTop=1e9;}
function call(path,cb){fetch(path).then(r=>r.text()).then(t=>{log('> '+path+'\\n'+t);if(cb)cb(t);}).catch(e=>{log('错误: '+e);if(cb)cb(null);});}
function act(path){call(path);}
function dev(){call('/api/usb/devices',t=>{document.getElementById('usbinfo').innerHTML='<pre>'+(t||'')+'</pre>';});}
function fwd(){call('/api/usb/start');}
function stopfwd(){call('/api/usb/stop');}
function allinone(){
  log('=== 开始一键推送 ===');
  fetch('/api/generate').then(r=>r.text()).then(t=>{
    log('[生成] '+t);
    return fetch('/api/usb/start').then(r=>r.text());
  }).then(t=>{
    log('[通道] '+t);
    if(t.indexOf('失败')>=0||t.indexOf('未安装')>=0||t.indexOf('未检测')>=0) return '通道未就绪，跳过推送';
    return fetch('/api/push').then(r=>r.text());
  }).then(t=>{
    log('[推送] '+t);
    return fetch('/api/status').then(r=>r.text());
  }).then(t=>{log('[状态] '+t);log('=== 完成 ===');}).catch(e=>log('错误: '+e));
}
fetch('/api/lan').then(r=>r.text()).then(t=>document.getElementById('lanurl').textContent=t);
</script></body></html>""".replace("__PP__", str(PHONE_PORT))


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("223.5.5.5", 80))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


def generate_files():
    u1 = str(uuid.uuid4()).upper()
    u2 = str(uuid.uuid4()).upper()
    delay = DELAY_TEMPLATE.replace("__UUID1__", u1).replace("__UUID2__", u2)
    with open(os.path.join(OUT, "delay-90.mobileconfig"), "w", encoding="utf-8", newline="\n") as f:
        f.write(delay)
    with open(os.path.join(OUT, "com.apple.MobileAsset.plist"), "w", encoding="utf-8", newline="\n") as f:
        f.write(ASUP_XML)
    return "已生成 output/delay-90.mobileconfig 和 output/com.apple.MobileAsset.plist"


_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_request(host, path, data=None, port=PHONE_PORT, timeout=15):
    url = "http://%s:%d%s" % (host, port, path)
    try:
        if data is None:
            with _opener.open(url, timeout=timeout) as r:
                return r.read().decode("utf-8", "replace")
        req = urllib.request.Request(url, data=data, method="POST")
        with _opener.open(req, timeout=timeout) as r:
            return r.read().decode("utf-8", "replace")
    except Exception as e:
        return "连接失败：%s" % e


# ---------- pymobiledevice3 USB 端口转发 ----------
_fwd_proc = None


def pm3_cmd():
    return [sys.executable, "-m", "pymobiledevice3"]


def pm3_available():
    try:
        import importlib.util
        return importlib.util.find_spec("pymobiledevice3") is not None
    except Exception:
        return False


def pm3_run(args, timeout=20):
    try:
        r = subprocess.run(pm3_cmd() + args, capture_output=True, text=True,
                           timeout=timeout, encoding="utf-8", errors="replace")
        return (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return "执行失败：%s" % e


def usb_devices():
    if not pm3_available():
        return "未安装 pymobiledevice3。请先运行：pip install pymobiledevice3"
    return pm3_run(["usbmux", "list"]).strip() or "未检测到 USB 设备（检查数据线、iTunes 驱动、信任此电脑）"


def port_open(host, port, timeout=1):
    s = socket.socket()
    s.settimeout(timeout)
    try:
        s.connect((host, port))
        return True
    except Exception:
        return False
    finally:
        s.close()


def usb_start():
    global _fwd_proc
    if not pm3_available():
        return "失败：未安装 pymobiledevice3，请先 pip install pymobiledevice3"
    if port_open("127.0.0.1", USB_LOCAL_PORT):
        return "数据线通道已在运行（本地端口 %d）" % USB_LOCAL_PORT
    devs = pm3_run(["usbmux", "list"])
    if "Serial" not in devs and "UDID" not in devs and "Device" not in devs:
        return "失败：未检测到 USB 设备。请在 iPhone 上点「信任此电脑」，并确认已装 iTunes 驱动。\n设备列表：\n" + devs
    try:
        _fwd_proc = subprocess.Popen(
            pm3_cmd() + ["usbmux", "forward", str(USB_LOCAL_PORT), str(PHONE_PORT)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=(subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0))
    except Exception as e:
        return "失败：启动转发进程出错：%s" % e
    for _ in range(20):
        if port_open("127.0.0.1", USB_LOCAL_PORT):
            return "成功：数据线通道已建立（本地 %d → 手机 %d）。手机 OTAAgent 需保持前台。" % (USB_LOCAL_PORT, PHONE_PORT)
        time.sleep(0.5)
    return "失败：转发进程已启动但端口 %d 未就绪。确认手机 OTAAgent 已打开并在前台。" % USB_LOCAL_PORT


def usb_stop():
    global _fwd_proc
    if _fwd_proc is not None:
        try:
            _fwd_proc.terminate()
            _fwd_proc.wait(timeout=5)
        except Exception:
            pass
        _fwd_proc = None
        return "已关闭数据线通道"
    return "通道未运行"


def phone_host():
    """USB 通道就绪则走数据线，否则回退 Wi-Fi（由界面传 IP）"""
    if port_open("127.0.0.1", USB_LOCAL_PORT):
        return "127.0.0.1", USB_LOCAL_PORT, "USB 数据线"
    return None, PHONE_PORT, "Wi-Fi"


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=HERE, **kw)

    def log_message(self, fmt, *args):
        pass

    def _send(self, body, ctype="text/plain; charset=utf-8"):
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            self._send(PAGE, "text/html; charset=utf-8")
            return
        if self.path == "/api/lan":
            self._send("http://%s:%d/" % (lan_ip(), PC_PORT))
            return
        if self.path == "/api/generate":
            self._send(generate_files())
            return
        if self.path == "/api/usb/devices":
            self._send(usb_devices())
            return
        if self.path == "/api/usb/start":
            self._send(usb_start())
            return
        if self.path == "/api/usb/stop":
            self._send(usb_stop())
            return
        if self.path == "/api/status":
            host, port, mode = phone_host()
            self._send(("[%s] " % mode) + http_request(host, "/status", port=port) if host else "通道未就绪，请先点「启动数据线通道」")
            return
        return super().do_GET()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        wifi_ip = raw.decode("utf-8", "replace").strip()
        host, port, mode = phone_host()
        if host is None and wifi_ip:
            host, mode = wifi_ip, "Wi-Fi"
        if host is None:
            self._send("通道未就绪：请先启动数据线通道，或在 Wi-Fi 模式下填写手机 IP")
            return
        if self.path == "/api/push":
            p = os.path.join(OUT, "com.apple.MobileAsset.plist")
            if not os.path.exists(p):
                self._send("请先生成文件")
                return
            with open(p, "rb") as f:
                self._send(("[%s] " % mode) + http_request(host, "/install", f.read(), port=port))
            return
        if self.path == "/api/remove":
            self._send(("[%s] " % mode) + http_request(host, "/remove", b"", port=port))
            return
        if self.path == "/api/status":
            self._send(("[%s] " % mode) + http_request(host, "/status", port=port))
            return
        self._send("未知接口")


def main():
    generate_files()
    ip = lan_ip()
    print("=" * 62)
    print("OTAAgent 电脑端控制台 v2.0（USB 直连版）")
    print("电脑浏览器: http://127.0.0.1:%d/" % PC_PORT)
    print("手机 Safari: http://%s:%d/  (下载延迟描述文件)" % (ip, PC_PORT))
    print("USB 转发本地端口: %d  ->  手机 %d" % (USB_LOCAL_PORT, PHONE_PORT))
    print("=" * 62)
    threading.Timer(1.0, lambda: webbrowser.open("http://127.0.0.1:%d/" % PC_PORT)).start()
    with socketserver.ThreadingTCPServer(("0.0.0.0", PC_PORT), Handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            usb_stop()
            print("\n已停止。")


if __name__ == "__main__":
    main()
