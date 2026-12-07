# Cardify — CardputerZero 上的 Spotify 遥控器

[English](README.md) · **简体中文** · [项目主页](https://imdrinkcat.github.io/cardify/zh.html)

在 M5Stack **CardputerZero**（Raspberry Pi CM0，Linux）上控制 Spotify 播放：播放/暂停、切歌、音量、进度、随机/循环、收藏、播放队列、歌单、搜索、切换播放设备。
通过 Spotify Web API 控制你**其他设备**上的 Spotify（手机、电脑、音箱等 Spotify Connect 设备）。

![正在播放](docs/screens/1_player@3x.png)

屏幕下方的数字键 **3 4 5 6 7 8 9** 正好对着屏幕底部的按钮栏：

<p align="center"><img src="docs/keymap.png" width="720" alt="按钮与数字键 3–9 对齐"></p>

- **3 / 9**（左右两个角上的小箭头）：切换标签页
- **4–8**：当前标签页里的 5 个按钮，按按钮正下方的键就行，不用记快捷键

| Player | Mode | Queue |
|---|---|---|
| ![](docs/screens/1_player@3x.png) | ![](docs/screens/2_mode@3x.png) | ![](docs/screens/3_queue@3x.png) |

| Lists | Search | Devices |
|---|---|---|
| ![](docs/screens/4_lists@3x.png) | ![](docs/screens/6_search_results@3x.png) | ![](docs/screens/7_devices@3x.png) |

- 纯 Python，直接写屏幕帧缓冲 `/dev/fb0`，从 evdev 读键盘，不需要编译
- 依赖：`python3-pil`、`python3-numpy`、`fonts-wqy-microhei`（中日文歌名），安装脚本会自动装
- 登录用 PKCE，设备上**不保存 Client Secret**，只保存 refresh token
- 会出现在 CardputerZero 启动器（APPLaunch）里，名字是 “Cardify”

> ⚠️ 用 API 控制播放需要 **Spotify Premium**。免费账号可以看到正在播放的内容，但切歌/暂停会报 “Premium required”。

---

## 1. 在 Spotify Developer 创建 App

1. 打开 <https://developer.spotify.com/dashboard>，登录，点 **Create app**
2. 填写：
   - **App name / description**：随意，例如 `CardputerZero Remote`
   - **Redirect URI**：`http://127.0.0.1:8888/callback`（必须完全一致；Spotify 不再接受 `localhost`，要写 `127.0.0.1`）
   - **Which API/SDKs**：勾选 **Web API**
3. 保存后进入 App 的 **Settings**，复制 **Client ID**（不需要 Client Secret）
4. 开发模式（Development mode）的 App 只有加入名单的账号能用：在 **User Management** 里添加你自己的 Spotify 账号邮箱。

## 2. 拷贝到 CardputerZero 并安装
先在 CardputerZero 上打开 SSH（刷机时在 M5 Imager 里勾选，或在首次启动向导/设置里开启），在 **IP Panel** 或 **Settings** 里查看 IP。

在电脑上带端口转发登录设备（把 `pi` 换成你的用户名，`192.168.1.50` 换成设备 IP；端口转发是为了下一步登录 Spotify 时浏览器能自动把授权码交给设备）：

```powershell
ssh -L 8888:127.0.0.1:8888 pi@192.168.1.50
```

在设备上下载并安装：

```sh
git clone https://github.com/imdrinkcat/cardify.git
cd cardify
sudo sh install.sh
```

以后更新：`cd ~/cardify && git pull && sudo sh install.sh`。

（设备上没有 `git` 的话，可以先 `sudo apt install git`，或者在电脑上下载 ZIP 解压后用 `scp -r` 拷过去。）
```

## 3. 登录 Spotify（只需一次）

仍在上面那个 SSH 会话里（**不要**用 sudo）：

```sh
cardify-auth --client-id 你的ClientID
```

它会打印一个链接 → 复制到电脑浏览器打开 → 登录并同意。
因为 SSH 开了 `-L 8888` 转发，浏览器跳转到 `127.0.0.1:8888` 时会自动完成；看到 “Spotify login done” 即可。
（如果浏览器显示无法连接：把地址栏里的完整网址复制，粘贴回 SSH 窗口按回车，也可以。）

登录信息保存在 `~/.config/cardify/config.json`。

## 4. 使用

在启动器里打开 **Cardify**；或 SSH 里运行 `cardify`。
先在手机/电脑上打开一次 Spotify，让它作为可控制的设备出现。

### 标签页和按钮

按钮的位置和 CardputerZero 官方 App 模板的导航栏一样，正对着屏幕下面的数字键，每个按钮左上角也印着对应的数字，按下时会闪一下绿色。

用 `3`（左下角 ◀）和 `9`（右下角 ▶）在 6 个标签页之间循环切换，右上角的小圆点表示当前在第几页：

| 标签页 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|
| **Player** 播放 | ⏮ 上一首 | ⏯ 播放/暂停 | ⏭ 下一首 | ♥ 收藏 | Queue 打开播放队列 |
| **Mode** 模式 | Shuf 随机 | Rep 循环（关→列表→单曲） | −10s | +10s | Help 帮助 |
| **Queue** 播放队列 | Reload | ▲ | Jump 跳到这首 | ▼ | Pg 翻页 |
| **Lists** 我的歌单 | Reload | ▲ | Play | ▼ | Pg 翻页 |
| **Search** 搜索 | Edit 输入 | ▲ | Play | ▼ | +Que 加入队列 |
| **Devices** 设备 | Reload | ▲ | Use 切到此设备 | ▼ | |

- **Queue**：第一行（绿色）是正在播放的歌，下面依次是接下来要播的（Next、+2、+3…）。选中一首按 `6` Jump，会连续切到下一首，直到播到这首；切歌后队列会自动刷新。Spotify 的接口一次最多返回约 20 首，也不支持从队列里删除歌曲。
- **Search**：按 `4` Edit 开始输入，这时数字键（包括 3 和 9）用来打字，`Enter` 搜索、`Esc` 结束输入、`Del` 删除。结果里按 `6` 会从这首歌开始播放整张专辑。
- 在列表里选中并播放后，会自动回到 Player 标签页。
- `Esc` 回到 Player，在 Player 里再按 `Esc` 退出。
- 屏幕上没有音量按钮（音量显示在进度条下方）；需要时可以用 `F` / `X`（Fn+↑ / Fn+↓）调节。

### 快捷键（可选）

熟练以后也可以直接用字母键（App 里按 `H` 能看到这张表）：

| 键 | 功能 |
|---|---|
| `Q` `P` `S` `D` | 直接跳到 Queue、Lists、Search（并开始输入）、Devices 标签页 |
| `Space` / `Enter` | 播放 / 暂停 |
| `Z` / `C`（或 Fn+Z / Fn+C = ← →） | 上一首 / 下一首；列表里翻页 |
| `F` / `X`（或 Fn+F / Fn+X = ↑ ↓） | 音量 + / −；列表里上下移动 |
| `L` `U` `R` `M` | 收藏、随机、循环、静音 |
| `,` / `.` | 后退 / 快进 10 秒 |
| `H` | 帮助 |
| `Esc` | 回到 Player / 退出 |

## 不用设备先试试

有 Python 3 + Pillow 的电脑上可以用假数据预览界面：

```sh
python3 -m cardify --demo --sim          # 弹出窗口，可以用键盘操作
python3 -m cardify --screenshot out/     # 只导出截图
```

## 常见问题

- **日志**：`~/.cache/cardify.log`
- **颜色红蓝反了**：编辑 `/usr/share/APPLaunch/applications/cardify.desktop`，把 Exec 改成 `/usr/local/bin/cardify --bgr`
- **画面方向不对**：同上加 `--rotate 90`（或 180 / 270）
- **按键没反应**：`cat /proc/bus/input/devices` 找到键盘的 `eventN`，然后在 `/usr/local/bin/cardify` 的 `exec` 那行前面加一行 `export CPZ_KEYBOARD=/dev/input/eventN`
- **启动器画面和 App 叠在一起**：先 `systemctl --user stop APPLaunch.service`，再从 SSH 运行 `cardify` 测试；之后 `systemctl --user start APPLaunch.service` 恢复
- **No active device**：手机/电脑上的 Spotify 长时间不用会从设备列表消失，打开一下 Spotify，再到 Devices 标签按 `4` Reload 刷新
- **403 / 账号相关错误**：确认 App 的 User Management 里有你的账号、账号是 Premium
- **“Login expired”**：重新运行 `cardify-auth`
- **卸载**：`sudo sh uninstall.sh`

## 文件结构

```
auth.py                  一次性登录（PKCE），生成 config.json
cardify/
  __main__.py            入口与参数
  spotify_api.py         Web API 客户端（标准库 urllib，自动刷新 token）
  worker.py              后台线程：轮询播放状态、执行命令、下载封面
  ui.py                  界面：6 个标签页（3/9 切换）与底部按钮栏（对齐 4–8 键）
  display.py             /dev/fb0 输出（RGB565/32 位，自动旋转）与桌面模拟窗口
  keys.py                evdev 键盘读取（含 Fn 组合键）
  demo.py                离线假数据
install.sh / uninstall.sh
launcher/cardify.desktop 启动器入口
tools/make_icon.py       生成启动器图标
```

## 可选：让 CardputerZero 自己也能出声

这个 App 是“遥控器”。如果想让 CardputerZero 本身成为一个 Spotify Connect 音箱（从 3.5mm 耳机口出声），可以另外安装 librespot / raspotify，它会出现在 Devices 标签的设备列表里。512MB 内存跑得动，但这一步不包含在本项目里。

## 协议

[MIT](LICENSE)。本项目与 Spotify 没有关联，也未获得其认可；Spotify 是 Spotify AB 的商标。
