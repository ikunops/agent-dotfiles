---
name: quark-drive-ops
description: 夸克网盘（Quark Drive）全操作手册：转存分享链接、批量重命名与撤销、上传下载（断点续传）、创建分享、目录浏览与搜索、文件移动/建夹、AI 总结问答。当需要「把某分享存到我网盘」「去掉文件名里的推广标记」「把这个课分享出去」「网盘里找 XX 文件」或排查夸克授权/环境问题时使用。含多账号预检、开放平台 fid 与网页版 fid 不可混用等实战要点。
---

# 夸克网盘操作手册（quark-drive-ops）

本手册使用另行安装的夸克开放平台 CLI。只需分享页截图时用 `pan-share-screenshots`。这里的网盘操作会联网，写入会改变真实文件。

## 1. 按账号预检

在受信任的本机配置中为每个账号设置独立安装目录和授权存储。下列变量是本手册的 Bash 调用约定，不要求 CLI 自己解析它们。不要提交本机配置或输出凭据。

- `QUARK_PROFILES_DIR` 为各安装目录的绝对父路径。`QUARK_ACCOUNT` 为用户明确选定的目录别名，不能默认选择第一个、上次使用的或已登录的账号。目录别名只是映射，必须另核对实际身份。
- `QUARK_NODE` 为与本机系统和 CLI 版本兼容的 Node 可执行文件绝对路径。按真实运行环境配置 CLI 支持的客户端渠道。
- `QUARK_SESSION_ID` 为本次会话唯一 ID，同一对话内复用。`QUARK_SESSION_INPUT` 为获准传给 CLI 的用户请求，不含口令。所有业务子命令由下面的函数统一附加会话参数。

在同一个 Bash 会话定义函数。先运行不带参数的本地预检，只检查配置、入口和运行时。返回非零立即停止并报告缺项，不自动安装、登录或切换账号。

```bash
quark_drive() (
  local name missing=0
  for name in QUARK_PROFILES_DIR QUARK_ACCOUNT QUARK_NODE QUARK_SESSION_ID QUARK_SESSION_INPUT; do
    if [[ -z ${!name:-} ]]; then
      printf '缺少 %s\n' "$name" >&2
      missing=1
    fi
  done
  (( missing == 0 )) || return 2
  [[ $QUARK_ACCOUNT =~ ^[a-zA-Z0-9_-]+$ ]] || { echo 'QUARK_ACCOUNT 别名无效' >&2; return 2; }
  [[ $QUARK_PROFILES_DIR == /* && -d $QUARK_PROFILES_DIR/$QUARK_ACCOUNT ]] ||
    { echo '缺少 QUARK_PROFILES_DIR 下指定的账号目录' >&2; return 2; }
  [[ $QUARK_NODE == /* && -f $QUARK_NODE && -x $QUARK_NODE ]] ||
    { echo 'QUARK_NODE 不可执行' >&2; return 2; }
  cd -- "$QUARK_PROFILES_DIR/$QUARK_ACCOUNT" || return 2
  local cli=scripts/quark-drive.cjs
  [[ -f $cli && -r $cli ]] || { echo '缺少可读的外部 CLI 入口' >&2; return 2; }
  "$QUARK_NODE" --version >/dev/null || { echo 'QUARK_NODE 运行失败' >&2; return 2; }
  (( $# )) || return 0
  "$QUARK_NODE" "$cli" "$@" --session-input "$QUARK_SESSION_INPUT" --session-id "$QUARK_SESSION_ID"
)
quark_drive
```

获准联网后，先用 `quark_drive get-user-info` 只读核对用户指定的账号和授权状态，不回显个人信息。缺授权、身份不符、存储共用或结果不明就停止，请用户在指定目录完成配置。切换账号后重新核验。写操作前确认目标、范围与影响。

## 2. 能对网盘做什么（能力全景）

| 能力 | 命令 | 关键参数 |
|---|---|---|
| 看目录 | `browse` | `--parent-fid <fid>`（根为 `0`）、`--page-size 100` |
| 搜自己网盘 | `search` | `--keyword`（≤50字）、`--search-type mix/video/doc/dir/package` |
| 看分享内容 | `share-detail` | `--url`、`--passcode`、`--pdir-fid` 逐层进 |
| 分享内搜文件 | `share-search` | `--url --keyword` |
| **转存** | `saveas` | `--url`、`--passcode`、`--to-pdir-path` 或 `--to-pdir-fid`、`--fid-list` 部分转存 |
| 查转存更新 | `get-share-update-list` → `get-share-update-files` | 只看新增了哪些文件 |
| 转存增量 | `saveas-update` | `--url`，自动存回上次目录 |
| 查上次转存目录 | `get-share-saved-dir` | `--url` → `data.pdir_fid` |
| **批量重命名** | `rename` | `--items-file`、`--batch-id` |
| **整批撤销改名** | `rename-revert` | `--batch-id`、`--record-file` |
| 上传 | `upload` | 本地路径 + `--parent-fid`；支持 `list/resume/delete` 续传 |
| 下载 | `download` | `--fid`、`--output-dir`、`--overwrite`；支持 `list/resume` |
| 创建分享 | `share` | `--title`、`--url-type 1`（公开）、`--expired-type 1`（永久） |
| 建文件夹 | `create-folder` | `--dir-path`、`--parent-fid` |
| 移动文件 | `move` | fids + `--target-fid` |
| AI 总结 | `summary` | `--query`、`--fid-list` |
| AI 问答 | `qa` | `--query`、`--fid-list` |
| 智能整理 | `organize` → `organize-copy`/`organize-move` | `--query` 自然语言 |
| 账号信息 | `get-user-info` | 返回昵称、已用/总容量 |
| 登录/换号 | `login` | 用户在本机交互授权，见 §7 |

## 3. 目录遍历的坑（重要）

`browse` 有两个互斥行为，**必须用 `--page-size 100`，不要用 `--all`**：

- `--all`：只返回**前 5 条**（真实 bug，total 显示 9 但只给 5 条）
- `--page-size 100`：返回全部，但输出格式变了——每行是 `type:"list"`，最后一行 `type:"result"` 只含 `{total, hasMore}`

所以解析时要收集所有 `type=="list"` 的行：

```python
for line in out.splitlines():
    d = json.loads(line)
    if d.get('action')=='browse' and d.get('type')=='list':
        collected.append(d['data'])       # 每个 data 是一个文件项
    elif d.get('action')=='browse' and d.get('type')=='result':
        return collected                   # 别从 result 里找 file_list
```

递归遍历大目录（几百个文件）要 5-10 分钟，**用 `setsid nohup` 后台跑 + 轮询 JSON 文件**，不要阻塞在 SSH 里（paramiko 会 socket.timeout）。

## 4. 批量重命名（最常用）

### 流程

1. 遍历拿到全部 `{fid, name, parent_fid}`
2. 按规则算出 `new_name`，生成 items JSON
3. **向用户展示**：总数 N、规则、前 5 条原名→新名（不展示 FID）
4. 用户确认后提交
5. 成功后可用原 batch 整批撤销

### items JSON 格式

```json
{
  "schema_version": 1,
  "items": [
    {"fid": "<完整FID>", "old_name": "原名.mp4", "new_name": "新名.mp4"}
  ]
}
```

约束：`fid`/`old_name`/`new_name` 非空；`new_name` 长度 ≤255；FID 不能重复；一个 batch 1~5000 条。

### 执行

```bash
BID=$("$QUARK_NODE" -e 'process.stdout.write(require("node:crypto").randomBytes(8).toString("hex"))') &&
  quark_drive rename --batch-id "$BID" --items-file "${ITEMS_FILE:?指定已确认清单的绝对路径}"
```

成功返回：

```json
{"code":0,"data":{"batch_id":"...","record_file":"<本机记录文件>",
 "total":308,"success_count":308,"fail_count":0,"skip_count":0}}
```

**内部保留 `batch_id` 和 `record_file`**（撤销要用），不向用户展示。

### 撤销

```bash
quark_drive rename-revert --batch-id "${BID:?缺少原批次}" --record-file "${RECORD_FILE:?缺少原记录文件绝对路径}"
```

一次 REVERT 覆盖该 batch 的一次正向请求。多个 batch 要分别撤销。

### 真实案例：去掉文件名推广标记

308 个文件全带 `【公众号：GG学习社】】` 后缀，正则 `【公众号：GG学习社】】` → 空串，一次 batch 全部改完，0 失败。改完用 `search --keyword "GG学习社"` 验证返回 0 条。

## 5. 转存分享链接

```bash
# 以下为不同场景，按已确认的计划只选对应命令
quark_drive saveas --url "${SHARE_URL:?缺少分享地址}" --to-pdir-path "${TARGET_DIR:?缺少目标目录}"
# 只存指定文件（先用 share-detail 核对）
quark_drive saveas --url "${SHARE_URL:?缺少分享地址}" --fid-list "${FID_LIST:?缺少文件列表}"
# 增量（仅限已转存过的链接，先查询再确认）
quark_drive get-share-update-files --url "${SHARE_URL:?缺少分享地址}"
quark_drive saveas-update --url "${SHARE_URL:?缺少分享地址}"
```

**目录参数规则**：用户没指定目录时**不要**传 `--to-pdir-fid 0`，直接省略让 CLI 用默认行为。

## 6. 开放平台 fid ≠ 网页版 fid

两套 fid 格式不同，**绝对不能混用**：

| 来源 | fid 形态 | 用途 |
|---|---|---|
| 开放平台 CLI（browse/search） | `~1xxx\|xxxx`（含竖线） | 所有 CLI 命令 |
| 网页版接口（drive-pc.quark.cn） | 32位十六进制 | 网页版 API |

**CLI 没有删除功能**。需要删除时说明影响，由用户在官方界面手动处理，禁止用浏览器脚本提交写请求。

## 7. 授权过期 / 换号

停止当前操作。让用户在所选目录按已安装 CLI 的登录说明进行交互授权，勿将口令写入命令行或日志。换号须明确指定新的 `QUARK_ACCOUNT` 并重新执行 §1 的本地检查和联网身份核对。

## 8. 常见错误

| 报错 | 原因 | 解法 |
|---|---|---|
| `code:-104 无法识别当前 Agent 环境` | 渠道未配置或不兼容 | 核对 CLI 对当前客户端的支持及本机渠道设置，不伪造环境 |
| `GLIBC_2.27 not found` | 运行时与系统不兼容 | 核对 `QUARK_NODE` 和系统要求，换兼容版本后重新预检 |
| `code:-100 unknown option '--fid'` | browse 的参数是 `--parent-fid` | 改参数名 |
| browse 只返回 5 条 | 用了 `--all` | 改用 `--page-size 100` 并解析 `type:list` |
| 转存失败 | 空间满 | `get-user-info` 查 `used`/`capacity` |
| `token [st invalid]` | 授权过期 | 重新 `login` |

## 9. 硬性约束

- **重命名/撤销必须先拿到用户明确确认**，展示总数+规则+前 5 条对照，确认后冻结计划
- 一个 batch 一次提交，**不自行分片**；超过 5000 条先做 5000 条再问
- `get-share-update-files` / `saveas-update` 成功后返回的 `msg` 必须**完整原样**展示，禁止改写
- 不要向用户暴露 batch_id、record_file、fid、协议字段等技术细节
- 搜索结果只作为中间步骤取 fid 时传 `--stdout-only`；要展示给用户时不传
