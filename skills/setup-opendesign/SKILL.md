---
name: setup-opendesign
description: Use when ./opendesign/index.html does not exist in the current project. Initialises the OpenDesign output folder structure, copies the viewer, and writes an empty manifest.
---

You are setting up the OpenDesign output environment for this project for the first time. Complete all steps below in order, then announce completion.

## Steps

1. **Download `viewer.html` from GitHub.**

   Fetch the file from:
   ```
   https://raw.githubusercontent.com/manalkaff/opendesign/main/skills/opendesign/viewer.html
   ```
   Write the response body directly to `./opendesign/index.html` (create `./opendesign/` first if it does not exist). If the fetch fails, tell the user:
   > Could not download the OpenDesign viewer. Check your internet connection and try again, or manually copy `viewer.html` from the opendesign plugin to `./opendesign/index.html`.

2. **Create output folders** if they do not already exist:
   - `./opendesign/mockups/`
   - `./opendesign/design-systems/`

3. **Write `./opendesign/manifest.json`** if it does not already exist:

   ```json
   {
     "generated": "<current ISO 8601 timestamp>",
     "sections": [
       {
         "id": "mockups",
         "label": "Mockups",
         "groups": []
       },
       {
         "id": "design-systems",
         "label": "Design Systems",
         "groups": []
       }
     ]
   }
   ```

4. **Announce to the user:**
   > OpenDesign is set up. Open `./opendesign/index.html` in your browser to view mockups. If previews don't load, serve the folder with `python -m http.server 8080` and open `http://localhost:8080/opendesign/`.

## 验收与边界

- 只在文件不存在时创建/写入：已有 `./opendesign/index.html`、`manifest.json` 不覆盖（重复执行应幂等）。
- 完成后核对三件事：`./opendesign/index.html` 存在且非空（下载失败会得到空文件 → 视为失败，重下或按第 1 步提示用户）；`mockups/` 与 `design-systems/` 目录存在；`manifest.json` 是合法 JSON。
- 下载失败 / 无网络 → 按第 1 步提示用户，不要写空文件冒充成功。
