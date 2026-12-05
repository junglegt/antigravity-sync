# 审查第三方浏览器扩展（涉登录流程时）

用在「需要装个社区扩展才能过验证」的场景。目的是在不安装、不运行的前提下，判断它会不会把账号数据发出去。

## 步骤

1. 下载 release 压缩包到 scratch，`file ext.zip` 确认是 Zip archive。
2. 解压后先读 `manifest.json`，重点看三项：
   - `host_permissions`：应当只有目标官方域名。出现陌生域名＝有外发通道。
   - `permissions`：`declarativeNetRequest`／`scripting` 能改写请求，是敏感权限，必须有正当理由；出现 `cookies`、`webRequest`、`<all_urls>` 属越权读取。
   - `content_scripts.matches`：范围是否只覆盖登录域名。
3. 用脚本列出每个 JS 的 URL 与危险调用：

```python
import zipfile, re, os
z = zipfile.ZipFile('ext.zip'); z.extractall('ext')
for root, _, fs in os.walk('ext'):
    for f in fs:
        if f.endswith('.js'):
            p = os.path.join(root, f)
            s = open(p, encoding='utf-8', errors='ignore').read()
            urls = sorted(set(re.findall(r'https?://[A-Za-z0-9._\-/:*]+', s)))
            print('=' * 10, p, len(s))
            print('  URLS:', urls)
            for kw in ['fetch(', 'XMLHttpRequest', 'sendBeacon', 'eval(', 'atob(', 'import(']:
                if kw in s:
                    print('  KW:', kw, s.count(kw))
```

4. 逐个 `fetch(` 打印上下文，看 URL 与 `credentials` 用法。

## 判据

| 看到 | 结论 |
|---|---|
| 所有 URL 都属于官方域名 | 无外发 |
| `fetch(..., {credentials:'include'})` 全部发往同源官方域名 | 正常：用你自己的登录态调官方自己的接口 |
| 出现第三方域名、上报端点、遥测 | 拒绝 |
| `eval(`／`atob(` 拼接远程代码 | 拒绝 |
| `import(` 远程脚本 | 拒绝 |

## 交付时必须讲的三件事

1. **权限范围**：只有哪几个域名、能改什么。
2. **它到底做了什么**（用一句人话讲清，例如「把验证方式从『发短号短信』换成『输手机号收验证码』，改的是交互路径不是破解账号」）。
3. **风险与回滚**：第三方工具可能被官方判定为异常行为；用完立刻在 `chrome://extensions/` 移除。涉及重要账号时建议先用不重要的账号试。
