<p align="center">
  <img src="resources/logo.png" alt="STC51 OneClick 芯片标志" width="140" height="140">
</p>

<h1 align="center">STC51 OneClick</h1>

<p align="center"><strong>打开一个 51 源文件，点一下，把程序写进板子。</strong></p>
<p align="center">Apple 芯片 Mac 上的 VS Code 扩展 · C / C51 / 汇编 · CH340 串口下载</p>

<p align="center">
  <a href="https://github.com/trying-T/stc51-oneclick-vscode/releases/latest"><img alt="最新版本" src="https://img.shields.io/github/v/release/trying-T/stc51-oneclick-vscode?style=flat-square&amp;label=release&amp;color=087f79"></a>
  <a href="LICENSE"><img alt="MIT 许可证" src="https://img.shields.io/badge/license-MIT-164e53?style=flat-square"></a>
  <a href="https://github.com/trying-T/stc51-oneclick-vscode/releases"><img alt="GitHub Release 下载量" src="https://img.shields.io/github/downloads/trying-T/stc51-oneclick-vscode/total?style=flat-square&amp;label=downloads&amp;color=27626a"></a>
  <a href="https://github.com/trying-T/stc51-oneclick-vscode/stargazers"><img alt="GitHub Stars" src="https://img.shields.io/github/stars/trying-T/stc51-oneclick-vscode?style=flat-square&amp;color=c66616"></a>
</p>

<p align="center">
  <a href="https://github.com/trying-T/stc51-oneclick-vscode/releases/latest/download/stc51-oneclick-darwin-arm64.vsix"><strong>下载 VSIX</strong></a> ·
  <a href="#classroom">适用场景</a> ·
  <a href="#first-flash">首次烧录</a> ·
  <a href="#ai-quickstart">复制 AI 快速启动提示词</a> ·
  <a href="examples/hello51">示例源码</a>
</p>

<a id="classroom"></a>

## 带着 Mac 上第一堂单片机实验课

**STC51 OneClick 是为用 Apple 芯片 Mac 学习 51 单片机的大学生做的。** 第一次实验，讲义上写着“用 Keil 编译，再用 PZ-ISP 下载到开发板”。如果你在 Mac 上下载、安装这两套工具不方便，可以在熟悉的 VS Code 里完成这次实验。

![三格漫画：学生拿着写有 Keil 和 PZ-ISP 的实验讲义，在 Mac 的 VS Code 里点击「51」烧录按钮，随后看到了开发板通过串口发回的两行 HELLO 51。](docs/images/first-51-lab.webp)

用 USB 数据线接上支持的开发板，打开随附的 `hello51.asm`，点右上角的 **51**。当插件连续收到两行 `HELLO 51`，你就知道程序已经在板上跑起来了。等课程开始写 C，装好 SDCC，打开自己的 `.c` 或 `.c51` 文件，同一个按钮就能编译、烧录。

<a id="first-flash"></a>

## 第一次烧录：让板子说出 HELLO 51

使用 **Apple 芯片 Mac、VS Code 1.90+、CH340 下载口**，以及能识别为 **STC89C516RD+ / LE516RD+（ID F110）** 的开发板。下载会覆盖板上原有的应用程序。

1. **安装扩展。** 在上方下载 VSIX。打开 VS Code 的「扩展」，从右上角 `…` 菜单选择「从 VSIX 安装」。如果 VS Code 提示重新加载窗口，按提示完成。
2. **打开示例。** 下载并解压[源码](https://github.com/trying-T/stc51-oneclick-vscode/archive/refs/heads/main.zip)，打开 [hello51.asm](examples/hello51/hello51.asm)。包内自带 AS31 汇编器和烧录库，Mac 还需要可运行的 `/usr/bin/python3`。打开可信的示例目录时，如 VS Code 询问工作区信任，可在核对路径后启用。若系统提示缺少 Apple 命令行工具，运行 `xcode-select --install`。使用 C 可打开 [hello51.c51](examples/hello51/hello51.c51)，并安装 SDCC，例如在已安装 Homebrew 的 Mac 上运行 `brew install sdcc`。
3. **接板，点击「51」。** 用 USB **数据线**连接板载下载口，关闭占用该串口的监视器。点击编辑器右上角的 **51 芯片图标**。扩展会保存当前文件、编译、识别下载口并核对芯片 ID。连接多个 CH340 时会让你选择目标。
4. **观察输出。** 在「输出 → STC51 烧录」查看进度和 HEX 路径。如果停在等待下载模式，保持 USB 连接，关、开一次板上电源。开始擦写后保持供电。
5. **验证运行。** 看到“各数据块校验通过”说明写入完成。原版汇编示例还会自动读取串口，连续收到两行 `HELLO 51` 后报告运行通过。C 示例可用串口监视器以 **2400 波特、8N1** 查看相同输出。

<a id="ai-quickstart"></a>

## 给 AI 的快速启动提示词

把下面整段交给能访问本机终端、文件和 VS Code 的 AI 助手：

```text
请帮我在这台 Mac 上配置 STC51 OneClick，并实际编译第一个 8051 示例。
官方仓库是 https://github.com/trying-T/stc51-oneclick-vscode 。

1. 检查 CPU 架构、VS Code 版本和 /usr/bin/python3。先阅读官方 README。
2. 从该仓库最新正式 Release 下载 darwin-arm64 的 VSIX 和 SHA256SUMS，
   校验 SHA-256 后安装进本机 VS Code，确认扩展 ID 为 local-lab.stc51-oneclick。
3. 在独立目录检出与 Release 标签一致的源码。检查 SDCC，编译 examples/hello51/hello51.c51，
   使用临时输出目录，告诉我 HEX 的实际路径。可以使用 README 中的离线编译命令。
4. 在 VS Code 打开这个 .c51 文件，指出编辑器右上角的「51」按钮。只列出当前检测到的
   CH340 串口；准备擦写前向我确认目标板与是否允许覆盖原程序。
5. 如果我同意，使用插件烧录到 F110 芯片。分别报告编译、写入校验和实际串口回读结果。
   遇到缺少板子或需要手动上电时，告诉我具体卡在哪一步。
```

## 支持范围

| 项目 | 当前支持 |
| --- | --- |
| 主机 | macOS，Apple Silicon（arm64），本地 VS Code |
| 芯片 | STC89C516RD+ / LE516RD+，ISP ID `F110` |
| 下载口 | CH340，USB VID:PID `1A86:7523`，STC89 ISP，2400 波特 |
| C | 单文件或 Keil 工程中的多个 `.c` / `.c51` 文件，**SDCC MCS-51 语法**，支持本地头文件 |
| 汇编 | `.asm`，AS31 语法 |
| 工具栏 | 可直接对当前源文件执行命令。查看 README 时点击图标会打开文件选择框 |

C 编译会查找 PATH、PlatformIO 的 `toolchain-sdcc` 和 Homebrew 安装位置。使用 Keil C51 专有寄存器声明或专有头文件的工程，需要先适配 SDCC。应用程序的串口速率由固件决定。要在源文件左下角也显示按钮，可在工作区设置中启用 `stc51.enabled`。

## 编译多文件工程（v1.2.0）

打开工程目录，保存所有修改，在 `User/main.c` 中点击 **51**。输出会显示工程名、目标名和参与编译的文件。该按钮会继续尝试烧录，仅检查编译请使用下方命令。

- 插件向上查找最近一层的 `.uvproj` 或 `.uvprojx`，按当前文件匹配目标。没有匹配项时沿用单文件模式，多个目标同时匹配时停止并提示。
- 插件读取目标级 C51 的 IncludePath 和简单宏（如 `FOSC_MHZ=12`），补充工程根目录及源文件目录，跳过明确排除的文件和组。各源文件独立编译后统一链接，无需在 main.c 中包含其他 .c 文件。
- 编译器仍为 SDCC。请检查寄存器声明、时钟宏和存储模型。插件不运行 Keil 构建脚本，不转换专用语法，不导入文件级编译选项，也不混合链接 Keil 汇编或二进制库。

## 无板编译与源码打包

在仓库根目录运行以下命令。两个编译命令只生成 HEX，适合先检查代码或交给 AI 验证。

```sh
build_dir="$(mktemp -d)"
/usr/bin/python3 -I -B backend/stc51.py build examples/hello51/hello51.asm "$build_dir/asm.hex"
/usr/bin/python3 -I -B backend/stc51.py build examples/hello51/hello51.c51 "$build_dir/c.hex"
ls -lh "$build_dir"/*.hex
# 多文件工程可将上方源文件换成自己的 User/main.c
# 运行编译回归测试
/usr/bin/python3 -B -m unittest discover -s tests
```

要在 Apple 芯片 Mac 上重建扩展，准备 Apple 命令行工具、Node.js 22+ 和 npm，然后运行：

```sh
sh tools/build-as31.sh
mkdir -p dist
npx --yes --package @vscode/vsce@4.1.1 vsce package --target darwin-arm64 \
  --no-dependencies --out dist/stc51-oneclick-darwin-arm64.vsix
```

## 遇到问题

| 看到的现象 | 下一步 |
| --- | --- |
| 板子亮灯，找不到 CH340 | 确认连接的是下载口，使用能传数据的 USB 线。运行 `/usr/bin/python3 -I -B backend/stc51.py ports` 查看端口清单。 |
| 能看到串口，一直等芯片应答 | 尝试板上电源开关冷启动。若 CH340 也随之掉电，有复位键的板可尝试关电后按住 RST，开电约两秒再松开。 |
| 芯片 ID 与 F110 不符 | 对照主芯片丝印检查板型。当前版本会在擦写前停止。 |
| 编译失败 | 在「STC51 烧录」输出中查看编译器的第一条错误，确认 SDCC 或 AS31 的源文件语法。 |

## 许可证

扩展原创代码和配套文档采用 [MIT 许可证](LICENSE)。随包提供的 AS31、stcgal、pySerial、IntelHex 和 tqdm 各自保留上游许可与署名。[第三方来源及许可](resources/licenses/sources.txt)
