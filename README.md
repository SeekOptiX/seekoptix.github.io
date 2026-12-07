# SeekOptiX 临时网站

北京析光科技有限公司（SeekOptiX）的临时官网：活细胞病理成像系统 SOX-HPS-L01（D-FFOCT）。

- 网址：https://seekoptix.github.io/
- 内容来源：https://nko5hmjm6afsg.ok.kimi.link （Kimi 生成的单页网站，中英双语）

## 结构

```
site/                    网站文件（GitHub Pages 发布的就是这个目录）
  index.html
  assets/                JS / CSS 打包文件
  images/                Logo、设备图、成像示例、公众号二维码
  favicon.png
scripts/mirror.py        从源链接整站镜像到 site/
.github/workflows/deploy.yml
```

镜像时会做三处处理：

1. 去掉 Kimi 平台脚本；
2. 把图片路径（`/images/`、`/partners/` 等）改为相对路径，并把这些图片一并下载；
3. **默认语言改为英文**（右上角“中”按钮切换中文），网页标题、描述也换成英文。想恢复默认中文，把 workflow 里的 `--lang=en` 改成 `--lang=zh` 再刷新一次。

## 更新内容

- **源链接上的网站改了**：在 GitHub 的 Actions → “Mirror & deploy” → Run workflow，勾选 *refresh*，会重新下载整站并发布。
- **直接改文字或图片**：替换 `site/images/` 里的同名图片，或在 `site/assets/index-*.js` 里改文字，提交到 main 即自动发布。
- **绑定自己的域名**（如 `www.seekoptix.com`）：在 `site/` 下新建 `CNAME` 文件写入域名，并在域名 DNS 里加一条指向 `seekoptix.github.io` 的 CNAME 记录，然后在仓库 Settings → Pages 里填上该域名。
