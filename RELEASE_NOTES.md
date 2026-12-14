# v0.1.0 · 网页上线体检

首个可用版本，MIT 免费开源。

- 最多 20 个同源 URL，排除外链、查询参数和动作样式链接。
- 请求前检查重定向，不提交表单、不执行页面脚本。
- 检查 HTTP 错误、图片 alt、表单标签、title、lang 和 viewport。
- 自动报告与真实浏览器验收清单分别输出，不伪造通过结论。
- 提供本地 HTML 离线模式，适合页面原型和私有页面。

## 下载使用

下载 web-acceptance-skill-v0.1.0.zip，完整解压后进入项目目录，运行 python scripts/install_skill.py 安装到 Codex。Python 3.11+，无须额外依赖。ZIP 中包含 Skill、脚本、测试及合成演示数据。

示例 HTML 报告位于 docs/demo/index.html，在本机浏览器打开即可查看。SHA256SUMS.txt 用于校验下载文件。

## 使用边界

不登录、不执行 JavaScript，不测视觉和真实业务流程，不提供完整安全扫描或 WCAG 合规认证。静态无发现不代表网站已验收。HTTP 访问使用用户当前系统网络配置。

这是首版，已经运行随包测试；没有跨所有操作系统和真实客户场景的完整测试报告。

## 支持作者

欢迎关注 https://github.com/nabuna936-web ，关注完全自愿。需要定制 Skill、业务流程适配或报告模板，请在仓库 SERVICES.md 中找到咨询入口。

