# Chinese Web Scraping — URL shapes, decoding, false successes

Field notes for CN portals (real-estate, e-commerce, media) that answer with
captchas instead of 403. Route order that has actually worked:
SEO/news page → `m.` subdomain → Sogou WeChat search → real browser.

## Decoding: assume GBK, never trust `text=True`

Chinese sites still ship GBK. `subprocess.run(..., text=True)` raises
`UnicodeDecodeError: 'utf-8' codec can't decode byte 0xb1` and kills the whole
batch. Take bytes and try decodings in order:

```python
def get(url, ua=UA_DESKTOP):
    b = subprocess.run(["curl","-sSL","-m","25","-A",ua,url],
                       capture_output=True).stdout
    for enc in ("utf-8", "gbk", "gb18030"):
        try: return b.decode(enc)
        except UnicodeDecodeError: pass
    return b.decode("utf-8", "ignore")
```

Always send `-A` (a current desktop Chrome UA) and `-H "Accept-Language:
zh-CN,zh;q=0.9"`; a bare curl gets the captcha 100% of the time.

## URL shapes worth trying

| Site | Guarded (don't bother) | Works with curl |
|---|---|---|
| 链家 | `xa.lianjia.com/xiaoqu/<id>/huxing/` → 200 + `登录` | `news.lianjia.com/xa/xiaoqu/<id>.html` → full blurb + per-room areas |
| 房天下 | `m.fang.com/xiaoqu/xian/<id>/huxing/` → redirects to the city home page | `m.fang.com/xiaoqu/xian/<id>.html` → listings, areas, room counts |
| 安居客 / 58 / 贝壳 | `xa.anjuke.com/sale/?kw=`, `xa.ke.com`, `xa.58.com/ershoufang` → captcha or `hip.ke.com/forbidden` | — |
| 楼盘网 | `xa.loupan.com/layout/...` → `401 需要验证` | — |
| 微信文章 | `mp.weixin.qq.com` direct links | `weixin.sogou.com/weixin?type=2&query=<kw>` result page |
| 图片 | `image.baidu.com/search/acjson` → ~80-byte empty body | `cn.bing.com/images/search?q=` HTML; image URLs sit in the `mediaurl=` query parameter (URL-encoded), **not** in `"murl":"..."` |

A `m.` subdomain is worth a probe on any CN portal whose desktop host blocks:
the mobile pages are usually rendered for feature phones and skip the WAF.
Bing image search on Chinese keywords returns heavy wallpaper noise — treat it
as a last resort, and verify each hit visually before using it.

## False successes on CN sites

Beyond the KB-sized interstitials, CN sites ship **very short 200 bodies**:

- `登录` (4 chars), `需要验证 请点击验证码进行验证`, `请输入验证码 ws:<ip>`
- a 302 to `callback.58.com/antibot/verifycode?...` or `hip.ke.com/forbidden`
- a page that renders the city home page instead of the requested object

Rule: after stripping tags, **a body under ~200 characters of text is a block,
not an empty page** — check for the target string before parsing.

## When the data simply isn't public

Some data does not exist on the open web, no matter the route: per-room wall
dimensions (开间/进深) of a residential floor plan, developer drawing sets,
internal specs. Listings expose built-up area, room counts and sometimes
per-room areas — never wall lengths; floor-plan images behind login are the
only source. Say so plainly and ask the user for the measurement or the plan
rather than inventing numbers. Absence of data is a finding, not a failure to
push harder.
