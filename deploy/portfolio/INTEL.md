# 情报引擎试用站

主域保留个人主页、`/intel-access`、`/intel-invites`、`/intel-preview`、发布回执和内部单点登录。独立的 `intel.ryder-sun-ai.com` 只服务受邀工作区、登记和访客操作。试用域名根路径要求会话，公开预览仍由主域提供。

## 上线顺序

1. 备份 Nginx 配置、现有两个站点的版本指针、服务文件和 SQLite 在线备份。先在数据接收端和内网同步端安装匹配的外部版，确认新批次含 `university.json`、`campus.json`、`labor.json` 和服务器私有的 `.library`。保留公共预览的独立投影。
2. 升级 `site_service.py` 和 `intel_invites.py`，保留主域已安装的 SSO 适配器。以站点服务用户运行 `python3 site_service.py init`，再重载服务。关注与收藏仅持久化邀请 ID、类型、内容或信源标识及操作时间。目录不可用时禁止回退到内网接口。
3. 将 `intel-library-zones.conf` 安装到 Nginx 的 `http` 配置目录，将访问和邀请路由放在现有 `/etc/nginx/ryder-site/` 下。初次部署不要启用 `intel-canonical.conf`。先发布主域构建并检查邀请和管理入口，原有短码和浏览器绑定继续有效。
4. 使用域名 CLI 预览并核准独立域名的 DNS 变更，保留主域、邮件和其他子域记录。待 A 记录生效，先用 HTTP 验证路径获取证书，然后安装 `intel-trial.conf`。每次重载前运行 `nginx -t`。
5. 执行 `python3 tests/check-intel-invite-assets.py https://intel.ryder-sun-ai.com`。用独立测试邀请核对登记、关注、收藏和撤销。不得使用正式收件人的链接验收。验证成功后使用 `npm run build` 生成主域站点，再启用 `/etc/nginx/ryder-site/intel-canonical.conf`。生产构建从 `.env.production` 读取公开的试用域名，管理端新建邀请会生成该域名的链接。若需回退到同域发放邀请，可用 `VITE_INTEL_ORIGIN='' npm run build` 重新构建。不要把任何密钥或个人邀请写入前端环境变量。
6. 使用 `publish-portfolio.sh` 发布构建，并将 `tests/check-intel-invite-assets.py` 同步到服务器检查器路径。先校验本地 CSS 和脚本，再校验已启用域名的在线资源和访问边界。任一在线检查失败都会恢复原站点指针。

两个主机各自使用仅限本机的安全 Cookie。已绑定主域的设备可在原地址继续访问，切换浏览器或域名须重新签发。不要将专属链接、口令、Cookie、个人信息、数据文件或服务器备份提交到仓库。

## 试用与退出

首次访问使用带片段的完整链接。短码仅用于已登记浏览器回访。登记时记录条款版本和香港处理同意，行为统计默认关闭。需要撤销时，在主域管理页撤销对应邀请。授权检查覆盖静态页面、数据、关注和收藏。

域名回退时，先移出 `intel-canonical.conf` 并重新加载 Nginx。恢复未设置试用域变量的主域构建。保留已签发链接对应主机的认证入口，避免现有访客无法回访。回退服务代码时保留新表，避免覆盖部署以来的登记和访问记录。
## 高校定向邀请与邮件配置

后台创建邀请时选择「高校定向 · 邮箱验证」，填写受邀邮箱和有效期。首次激活需要完整邀请链接与邮箱验证码。激活后，访客可在邀请页选择「用邮箱验证码登录」。每人最多保留五个会话，所有设备使用同一份收藏和关注。管理页可查看邮箱、激活状态和最近邮箱登录时间，并可调整有效期或撤销访问。

在正式服务器的 `/etc/ryder-site/intel-mail.env` 中配置以下变量。文件仅允许 root 读取和写入。配置文件与授权码应保留在服务器，勿加入 Git。

```ini
INTEL_SMTP_HOST=smtp.qiye.aliyun.com
INTEL_SMTP_USER=sender@example.org
INTEL_SMTP_PASSWORD=
INTEL_OTP_KEY=
```

使用允许 SMTP 的邮箱账号和客户端授权码，支持 TLS 465。为 `INTEL_OTP_KEY` 生成至少 32 字符的随机值，例如运行 `openssl rand -hex 32`。同时安装 `intel_mail.py`、`intel_invites.py` 和更新后的 `ryder-site.service`。站点重启前确认数据库已备份，先初始化新增表，再重启站点和引入该模块的 `ryder-intel-auth`。用独立测试邀请验证实际邮件投递、跨设备登录及撤销后，再切换邀请与管理页静态构建。
