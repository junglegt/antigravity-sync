# Google Antigravity 的账号验证

## 现象

登录后停在 `Further action is required to use Antigravity`。点 Verify → 二维码 → 扫码后要求手机**主动发短信**到美国短号 `244444`（另有 `96831`），短信显示已发送但 Google 收不到，页面无替代方式。

## 机制

- 这是 Google 的**设备二次验证（device verification）**，不是 Antigravity 自己的逻辑，所以重装、清缓存、换账号都不改变行为。
- 触发因素：账号关联地区、出口 IP 的类型与地区、登录环境突变（新设备、节点跳区）。
- 官方 FAQ 的地区列表**不含中国大陆与香港**；付费订阅（AI Pro／Ultra）也不豁免。
- 这是全球性问题，印度、台湾、西班牙、新加坡用户都有同款报告，不是中国号码专属。

## 入口差异（最关键的坑）

同一套验证流程，入口不同决定了能不能降级：

| 入口 | 可降级？ |
|---|---|
| `console.cloud.google.com` → 右上角 Cloud Shell `[>_]` → 弹窗里点 Verify | 可以，`continue` 参数是干净的 `uplevelingstep/selection` |
| 客户端自己弹的二维码页 | 不行，会被 Google 重新打回二维码 |

所以「我已经在 Cloud Shell 里试过了还是不行」，**先确认他是从 Cloud Shell 图标进的，还是在浏览器里开着客户端二维码页操作的**。

## 已知路径

- 换**非美国**节点（香港／日本／新加坡），多位用户反馈会从「让你发短信」变成「Google 发给你验证码」。
- 先在账号侧做前置：`myaccount.google.com/age-verification` 完成年龄验证、清空 `myaccount.google.com/security` 里待处理的「是您本人吗？」，再做客户端侧验证。
- 命令面板 `Antigravity: Reset Onboarding` + 无痕窗口重走 OAuth。
- 独立版 Standalone 与 IDE 版触发的验证形式可能不同，换版本试。
- Pay As You Go（自有 Cloud 项目 + 按 token 计费）绕开个人账号设备验证，需绑卡。
- 登录链路涉及的域名：`accounts.google.com`、`oauth2.googleapis.com`、`antigravity.google`、`www.googleapis.com`。可用 `curl -x <代理>` 逐个验证连通性。

## 社区降级扩展

`github.com/havenicec/google-qr-sms-helper`（MIT，Manifest V3）。

只读审查结论：所有请求只发往 `accounts.google.com`，无 `eval`／`atob`／`sendBeacon`，`host_permissions` 仅 `accounts.google.com`、`console.cloud.google.com`、`g.co`；做法是提取二维码页 token 后调 Google 自己的 batchexecute 接口注入「非 Android 回退」状态，把流程切到「输手机号收验证码」。

**验证状态：2026-12 用户按「Cloud Shell 入口 + 本扩展」操作后报告登录成功**（未逐项确认是哪一环生效）。使用时仍按 `references/third-party-extension-review.md` 自行复核，用完立即移除扩展，并提醒用户第三方工具存在被官方判定异常的风险。
