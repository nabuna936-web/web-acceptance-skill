# 网页上线体检 · Web Acceptance

网站能打开，不等于能交付。这个 Skill 先做有边界的 HTTP 与 HTML 检查，再明确列出需要在真实浏览器中验证的业务流程。

Bounded read-only web checks with actionable HTML findings and a separate real-browser acceptance checklist.

**MIT 免费开放源码。欢迎 [关注作者 nabuna936-web](https://github.com/nabuna936-web)，也欢迎给本仓库 Star，帮助更多人找到它。关注完全自愿，使用无需关注或付款。**

需要把这个 Skill 接入自己的业务，或定制 Skill、报告和工作流？查看 [定制服务](SERVICES.md)，通过 [服务咨询表单](https://github.com/nabuna936-web/web-acceptance-skill/issues/new?template=service.yml) 联系作者。

![示例报告预览，数据全部为合成示例](docs/preview.svg)

[分步结果示意 GIF](docs/demo.gif) · [MP4 演示](docs/demo.mp4)

[下载 Skill](https://github.com/nabuna936-web/web-acceptance-skill/releases/latest) · [Skill 指令](SKILL.md) · [使用说明](#快速开始) · [隐私](PRIVACY.md)

## 能做什么

- 最多 20 个同源 URL，排除外链、查询参数和动作样式链接。
- 请求前检查重定向，不提交表单、不执行页面脚本。
- 检查 HTTP 错误、图片 alt、表单标签、title、lang 和 viewport。
- 自动报告与真实浏览器验收清单分别输出，不伪造通过结论。
- 提供本地 HTML 离线模式，适合页面原型和私有页面。

## 快速开始

需要 Python 3.11+，运行脚本仅使用标准库，无须 pip 安装。Windows 可以把下方的 python 改为 py -3.11，macOS/Linux 可用 python3。

下载 Releases 中的 ZIP，解压后进入项目目录，将 Skill 安装到本机 Codex。

~~~text
python scripts/install_skill.py
~~~

若已安装同名目录，脚本会停止，先比较本地改动再更新。支持 --skills-dir 指定其他技能目录。安装源目录名带 -main 也不影响安装后的 Skill 名称。

在 Codex 里直接说下面这句话。

~~~text
使用 $web-acceptance-skill，为我的网站做上线前检查，给出静态报告和需要实际浏览器验证的事项。
~~~

也可以直接运行命令生成示例报告。

~~~text
python scripts/audit.py --html examples/shop.html --output outputs/demo
~~~

打开新生成目录中的 index.html，可搜索结果，并用浏览器打印为 PDF。示例命令只用合成数据。再次运行时请更换输出目录，避免覆盖已有报告。

## 演示和测试

examples 目录包含合成输入，docs/demo 包含实际运行脚本生成的示例报告。下载报告后用浏览器打开 index.html，GitHub 文件页不会直接执行 HTML。

~~~text
python -m unittest discover -s tests -v
~~~

首版包含 3 项核心测试，覆盖具体边界，详见 tests。测试在本地执行，不代表已在所有平台或真实客户场景验证。

## 使用边界

不登录、不执行 JavaScript，不测视觉和真实业务流程，不提供完整安全扫描或 WCAG 合规认证。静态无发现不代表网站已验收。HTTP 访问使用用户当前系统网络配置。

报告和数据默认留在本地。不要把私人报告加入公开仓库。三个新 Skill 来自热门用途调研，目前没有热门排名或市场验证。[选题来源](references/research.md)列出调研日期和来源，代码与文档为本次原创。

## 定制与授权

MIT 许可允许免费和商业使用，见 [LICENSE](LICENSE)。开源版已提供上面列出的功能，其他需求需另行评估，提交咨询不产生订单。

- [关注作者](https://github.com/nabuna936-web)
- [定制 Skill / 业务流程适配](SERVICES.md)
- [报告问题](https://github.com/nabuna936-web/web-acceptance-skill/issues)

如果发现问题，优先提供合成输入和复现步骤，不要公开密钥、真实客户资料或完整私人日志。

