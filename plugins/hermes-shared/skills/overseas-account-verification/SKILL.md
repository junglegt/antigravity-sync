---
name: overseas-account-verification
description: 境外服务登录被风控：手机验证、短号短信、地区不符。
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [account, verification, sms, region-lock, google, antigravity, troubleshooting]
    related_skills: [windows-network-proxy-dns, blocked-page-recovery]
---

# 境外服务账号验证 / 风控受阻

## When to Use

命中任一即用本技能：

- 登录境外服务时卡在 `Further action is required`、`Verify your account`、扫码或短信验证页。
- 提示地区不支持、`not eligible`、`not available in your location`。
- 用户说「手机收不到验证码」「号码发不出短信」「验证一直过不去」。
- 验证已通过，但订阅／续费时卡在支付方式、地区不符或「所在地区不可用」。

不适用：密码错误、账号已被封（走官方申诉表单）、单纯网络不通（用 `windows-network-proxy-dns`）。

## 铁律

1. **先分清「接收验证码」还是「主动发短信」** —— 这是整类问题的分水岭，决定有没有解。看错误文案或让用户描述页面，不要假设。
2. **不代用户填手机号、收验证码、提交任何凭据。** 这类页面一律让本人操作。
3. **不推荐接码平台、VoIP 虚拟号、他人代验证。** 违反 ToS 有封号风险；新一轮风控下这类号码基本失效；把账号交给第三方＝账号访问共享。
4. **没验证过的方案不许包装成「已验证有效」。** 明确标注它是官方建议、社区经验、还是本人实测。
5. **单位管控软件（iProtect／Cloud Core 等）不绕过**，需要时走单位 IT。

## 第 1 步：判定验证类型

| 现象 | 类型 | 可行性 |
|---|---|---|
| 要求「发送短信到 244444／96831 等短号」 | 主动发 US short code | 中国运营商号码基本不可能成功 |
| 「输入手机号接收 6 位验证码」 | 接收短信 | +86 可正常收，这条路通 |
| 二维码跨设备扫码 | device verification | 可降级成接收短信，见第 3 步 |
| `not eligible`／地区不支持 | 地区或资格 | 改账号关联地区，见第 4 步 |
| 人脸／证件核验 | 身份核验 | 只能本人做，无替代 |

**机制**：美国 short code 是 A2P 商业短号，跨境投递需要运营商间协议，三大运营商对普通用户号码一律不放行。所以「加 +1／+852 前缀」「去营业厅开国际短信」这类偏方**基本无效**，不要陪用户在这条路上反复试——反复失败还会把账号风控分拉高。

## 第 2 步：先降风控（零成本，优先做）

- **换非美国节点。** 美国出口会让验证流程默认使用美国短号，这正是卡死的直接原因；换香港／日本／新加坡常会变成「接收验证码」。
- 账号侧前置，逐项清干净：年龄验证、`myaccount.google.com/security` 里所有待处理的「是您本人吗？」提示、账号关联地区是否在支持列表。
- 客户端侧：很多客户端有 `Reset Onboarding` 类命令，执行后用**无痕窗口**重走 OAuth，避免旧会话干扰。
- 线路要稳定不跳区、不用数据中心 IP。反复弹验证多半是 IP 被判可疑，**换设备解决不了 IP 问题**，顺序是先修网络再折腾设备。

## 第 3 步：把「发短信」降级成「收验证码」

思路不是硬碰客户端弹的二维码页，而是换一个**能出现传统短信验证界面**的入口。

- 同一套验证流程，不同入口的 `continue` 参数干净程度不同：云控制台／Cloud Shell 触发的窗口参数干净、可降级；客户端自己弹的多层嵌套重定向会被打回二维码。**用户说「Cloud Shell 试过了还是不行」，先查他是不是从客户端页面点进去的。**
- 同一产品的独立版（Standalone）与插件／IDE 版，触发的验证形式可能不同，换个版本试。
- 社区有浏览器扩展专门做这个降级（提取二维码页 token、调官方 batchexecute 接口注入「非 Android 回退」状态）。**装之前必须审代码**，审法见 `references/third-party-extension-review.md`。

## 第 4 步：地区 / 资格

- 支持地区以官方 FAQ 为准，中国大陆与香港通常不在列表内。
- 账号关联地区更正：Google 走 `policies.google.com/country-association-form`，理由写「长期在海外」之类即可。
- 改地区**不立即生效**，旧地区仍会持续触发风控。

## 第 5 步：换认证方式（绕开个人账号设备验证）

个人账号验证彻底走不通时，改为「按项目授权」：

- 自有云项目 + 按量计费（如 Google Cloud Pay As You Go），走云计费授权而非个人账号设备验证。
- 服务端 ADC／服务账号（`gcloud auth application-default login`），在 Cloud Shell 或 CI 里跑。
- API Key／Express Mode（产品支持时）。
- 代价：绑卡、按量付费、没有订阅配额。对只想白嫖免费额度的用户不成立，要如实讲清成本。

## 坑

- **验证通过 ≠ 能用。** 还要 IP 落在支持地区、客户端走全局代理、账号地区合规，三缺一照样报错。
- **「关掉代理再验证」是官方建议，但对必须靠代理才能访问的域名不适用。** 正确折中是换非美国节点，不是断代理。
- **别把「换个手机扫」当成解法。** 设备验证判的是环境，不是设备。
- **一次会话里没跑通就如实说没跑通**，给出待验证的方案并说清哪一步需要用户回报结果。

## 参考

- `references/antigravity.md` —— Google Antigravity 的具体验证入口差异、已知路径与验证状态。
- `references/third-party-extension-review.md` —— 装浏览器扩展前怎么只读审查它有没有外发账号数据。
- `references/subscription-payment.md` —— 验证通过后订阅 Google AI 的付款路径、免税地址与常见拒付代码。
