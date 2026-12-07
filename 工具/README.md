# 生成与检查工具

在项目根目录运行命令。工具只依赖项目内文件，不需要原整理工作目录。

```sh
python3 -m pip install -r 工具/requirements.txt
python3 工具/build_word.py
python3 工具/check_project.py
```

也可以只生成一个年度或一个版本：

```sh
python3 工具/build_word.py --year 2024 --language 中文版
```

Word使用宋体家族和Times New Roman，固定宽度英文表格使用Courier New。生成时需要阅读软件具备相应字体或合适的中文替代字体。原始图片嵌入Word时转换为RGB，以兼容CMYK JPEG照片。

中英对照由已审核的段落组或原文页组成。`校对记录/对齐数据.json`保存对应关系；修改原文或译文后，先更新这份数据，再生成对照版：

```sh
python3 工具/build_bilingual.py
python3 工具/build_word.py
python3 工具/check_project.py
```

检查工具核对48年及8份补充资料的文件覆盖、原始资料哈希、本地链接，以及Markdown与Word的数字序列、中文字符序列和英文词序。通过这些检查不能替代语义校对或Word逐页视觉终审。

补充原件单独登记在`校对记录/补充资料清单.json`，三套全文各8份（7份2025—2026年资料及1篇1984年专题），与48篇原年度信分开登记。检查工具也会验证这些PDF的文件头、大小和哈希。需要恢复缺失的已登记原件时运行：

```sh
python3 工具/fetch_supplements.py
```

下载工具只读取清单中已核实的官网地址；原件与登记哈希不同会停止，不会自动改稿、自动翻译或把资料索引当作译文。

修改Word样式后，应重新使用LibreOffice导出PDF与页面图片，检查字体、表格、图片和分页。页面图片属于排版检查资料，不放进阅读目录。

补充资料从已审核的页级对齐数据生成三套Markdown，再生成24份Word：

```sh
python3 工具/build_supplements.py
python3 工具/build_word.py --supplements
python3 工具/check_project.py
```

对应数据为`校对记录/补充对齐数据.json`。`build_word.py`不带参数会生成全部168份Word；`--stem 文件名`可仅生成指定补充资料。

`check_project.py`同时调用`audit_collection.py`，核对56份资料的单语正文与对齐数据、中英对照正文、Markdown表格结构，以及Word与Markdown、已有渲染检查记录的哈希绑定。仅改Markdown后，需先更新对应对齐数据、生成对照版及Word，再重新渲染并更新Word检查记录；校验不会把旧渲染记录当作新稿认证。

1984年专题原件是用户提供的浏览器打印PDF，下载工具仅核验其已有哈希，不会用网页地址替换PDF；缺失时需要恢复用户提供的文件。

大学演讲资料目录与简短中文导读单独维护在`大学演讲/`，不计入56份全文、168份正文Word。更新`大学演讲/README.md`及来源清单后，用`python3 工具/build_university_guide.py`重建目录导读Word，并重新渲染检查；该文件的检查记录为`校对记录/大学演讲补充检查.json`。

下载大学演讲来源到本地（系统需有Python 3和curl，不需额外Python包）：

```sh
python3 工具/download_university_sources.py
```

默认保存到`~/Downloads/巴菲特大学演讲`。可指定`--output 目录`，也可使用`--proxy http://127.0.0.1:7890`或SOCKS代理；`--no-proxy`可忽略环境代理并尝试直连。脚本覆盖9组新增校园资料，下载4份已登记英文PDF和可访问的报道网页，视频只保存`.webloc`入口；运行结果写入`下载清单.json`及`打开下载入口.html`。网页未逐句校验，不等于完整实录；失败项保留原始网址并以非零退出码提示。重跑会校验已有PDF，不覆盖内容不同的文件。
