# 体检命令配方

全部只读。路径含中文/空格时加引号。

## 1. 确认盘与真实文件系统

```bash
ls -la /Volumes/
diskutil list external
diskutil info /dev/diskN | grep -E 'File System Personality|Volume Name|Mounted|Volume Free Space'
```

`diskutil list` 的 TYPE 列（`Windows_NTFS` / `DOS_FAT_32`）只描述 MBR 分区标记，**不是文件系统**。看 `diskutil info` 的 `File System Personality`：exFAT 可读写，NTFS 只读。

## 2. 分级规模（后台跑）

```bash
cd /Volumes/<盘> && { du -sh -- * 2>/dev/null | sort -hr; echo '--'; find . -type f 2>/dev/null | wc -l; } > /tmp/inv.txt
```

## 3. 格式分布（必须排除缓存目录）

```bash
find /Volumes/<盘> -type f \
  -not -path '*/WXWorkLocal/*' -not -path '*/$RECYCLE.BIN/*' \
  -not -path '*/System Volume Information/*' -not -path '*/.Spotlight-V100/*' \
  2>/dev/null | sed 's|.*/||; s/.*\.//' | tr 'A-Z' 'a-z' | sort | uniq -c | sort -rn | head -20
```

不排除缓存时图片会淹掉一切（某盘 29917 个 png 里 26500 个在聊天缓存里）。

## 4. 重复件（文件名 + 大小，结果是下限）

不读内容的保守配对，速度快；实际重复量通常比它高。

```python
import os, collections
root='/Volumes/<盘>'
skip={'WXWorkLocal','$RECYCLE.BIN','System Volume Information','.Spotlight-V100','.fseventsd'}
d=collections.defaultdict(list)
for dp,dn,fs in os.walk(root):
    rel=os.path.relpath(dp,root)
    if rel!='.' and rel.split(os.sep)[0] in skip:
        dn[:]=[]; continue
    for f in fs:
        p=os.path.join(dp,f)
        try: s=os.path.getsize(p)
        except Exception: continue
        if s<10240: continue
        d[(f.lower(),s)].append(p)
g={k:v for k,v in d.items() if len(v)>1}
print(len(g),'组', sum(k[1]*(len(v)-1) for k,v in g.items())/1e9,'GB')
for k,v in sorted(g.items(), key=lambda x:-x[0][1]*(len(x[1])-1))[:25]:
    print(f'{k[1]/1e6:7.1f}MB x{len(v)}  {k[0][:55]}')
```

## 5. 分类目录密度（决定一级结构用）

```bash
find /Volumes/<盘>/2022试气 /Volumes/<盘>/2023试气 /Volumes/<盘>/2024试气 -type f 2>/dev/null \
 | awk -F/ '{print $4"/"$5}' | sort | uniq -c | sort -rn | head -40
```

`$4/$5` 取“年份目录/二级分类”。密度最高的几块就是真实工作重心。

## 6. 聊天缓存独有性比对（关键一步）

```python
import os
root='/Volumes/<盘>'
doc_ext={'.doc','.docx','.xls','.xlsx','.ppt','.pptx','.pdf','.wps','.et','.dps'}
names=set()
for dp,dn,fs in os.walk(root):
    rel=os.path.relpath(dp,root)
    if rel=='_隔离区' or rel.startswith('_隔离区'+os.sep):
        dn[:]=[]; continue
    for f in fs: names.add(f.lower())
cache=os.path.join(root,'_隔离区','WXWorkLocal')
uniq=[]
for dp,dn,fs in os.walk(cache):
    for f in fs:
        if os.path.splitext(f)[1].lower() not in doc_ext: continue
        if f.lower() in names: continue
        p=os.path.join(dp,f)
        uniq.append((os.path.getsize(p),p))
print(len(uniq), f'{sum(u[0] for u in uniq)/1e9:.2f} GB 只在缓存里')
```

结果里“同名”只是弱判据：另存过但改了名的会算进来（假阳性，无害），工作区有同名但内容不同的会漏（假阴性，少）。命中量大就证明缓存里有孤本，**不能跟着缓存一起删**。

提取时按 `Cache/chat/file/YYYYMM/` 的月份还原到 `00-收件箱/YYYY-MM/`，并按（文件名, 大小）去重——同一文件常在 `Profiles/<hash>/Cache/` 和 `<数字ID>/Cache/` 各存一份。同时写 `_来源日志.txt` 记录原路径，便于追溯是谁什么时候发的。

提取完不要全部逐份归类：近一半是日报/周报类过程文件，按 `references/splitting-execution.md` 第七节分层处理。另外查一下月份是否连续——月份断档通常意味着用户在其他机器上用过同一个工具，那段时间的文件不在这块盘上。

## 7. 隔离（同卷 mv，秒级）

```bash
mkdir -p /Volumes/<盘>/_隔离区
mv /Volumes/<盘>/WXWorkLocal /Volumes/<盘>/_隔离区/
mv /Volumes/<盘>/'$RECYCLE.BIN' /Volumes/<盘>/_隔离区/   # $ 要用单引号包住
```

同卷 mv 是 rename：不额外占空间，**也不释放空间**。必须向用户说明“可用空间没变”，真释放要删 `_隔离区`。
