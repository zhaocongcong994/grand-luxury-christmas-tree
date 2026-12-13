# 🎄 Christmas Tree

<p align="center">
  <b>零依赖单文件 3D 交互式手势圣诞树 · 支持圣诞树 / 星云散开 / 圣诞花环 / 玫瑰金爱心 / 照片凝视五态丝滑变形</b>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Three.js-0.160.0-black?logo=threedotjs" alt="Three.js">
  <img src="https://img.shields.io/badge/MediaPipe-Hand%20Landmarker-0097A7" alt="MediaPipe">
  <img src="https://img.shields.io/badge/Single--File-HTML5%20%2B%20WebGL-e5be67" alt="Single-File HTML">
  <img src="https://img.shields.io/badge/Mobile-Portrait%20Ready-2ea44f" alt="Mobile Ready">
</p>

---

## ✨ 项目简介

**解决的问题**：想要送出一棵既有高定视觉质感、又能挂载私密合照、还能通过摄像头手势实时互动的 3D 圣诞树，同时不需要复杂的前端构建环境和后端服务器。

**方案亮点**：全部逻辑封装在单个 HTML 文件（`圣诞树new.html`）中，基于 **Three.js + 自定义 Bokeh 粒子着色器 + MediaPipe 手部 21 关键点识别**，本地上传照片完全在浏览器端压缩处理，并支持一键导出内嵌 Base64 照片的独立 HTML 礼物文件。

| 核心特性 | 体验亮点 |
| :--- | :--- |
| **五态丝滑粒子变形** | 圣诞树（`TREE`）、星云散开（`SCATTER`）、照片凝视（`FOCUS`）、圣诞花环（`WREATH`）、玫瑰金爱心（`HEART`）之间流光旋涡过渡 |
| **五种防冲突隔空手势** | 握拳、五指张开、OK 捏合、单手比 O、单手比心精准区分，自带 3 帧防抖与实时骨骼预览窗 |
| **本地照片墙 + 单文件导出** | 支持批量上传本地照片（无硬性张数限制，自动压缩至 1024px JPEG），一键导出内嵌 Base64 的独立 HTML |
| **桌面 + 手机竖屏自适应** | 桌面支持鼠标拖拽 / 滚轮缩放 / 快捷键，手机竖屏自动拉远相机景深，花环与爱心完整入画不被裁切 |
| **离线圣诞八音盒配乐** | 纯 Web Audio API 合成《平安夜》与《铃儿响叮当》双曲循环，零外链依赖，支持一键开关与形态切换风铃音效 |

---

## 🚀 快速开始

### 方式一：本地启动（推荐，支持摄像头手势）

```bash
git clone https://github.com/zhaocongcong994/grand-luxury-christmas-tree.git
cd grand-luxury-christmas-tree

# 使用 Python 启动本地静态服务（macOS / Linux / Windows 通用）
python3 -m http.server 8080
```

在浏览器访问：`http://localhost:8080/`（或 `http://localhost:8080/圣诞树new.html`），允许摄像头权限即可体验手势互动。

### 方式二：GitHub Pages 在线部署（手机端最推荐）

1. 进入本仓库的 **Settings → Pages**；
2. Source 选择 `Deploy from a branch`，分支选择 `main` / `/ (root)` 并保存；
3. 等待约 1 分钟即可通过 `https://zhaocongcong994.github.io/<仓库名>/` 在电脑或手机浏览器中直接打开（HTTPS 下手机前置摄像头手势完整可用）。

### 方式三：Node.js 本地预览

```bash
npx serve .
```

---

## 🖐 手势与交互指南

### 摄像头隔空手势

| 手势动作 | 触发形态 | 说明 |
| :--- | :--- | :--- |
| **✊ 握拳** | 合拢 · `TREE` | 粒子与挂饰聚合成高定松绿鎏金圣诞树 |
| **🖐 五指张开** | 散开 · `SCATTER` | 化作 360° 环绕星云，移动手掌可实时旋转视角 |
| **👌 OK 捏合** | 凝视 · `FOCUS` | 拇指与食指捏合（其余手指自然伸直），将一张照片放大至镜头正中央 |
| **⭕ 单手比 O** | 花环 · `WREATH` | 四指弯拱聚向拇指尖形成中空圆环，切换为 3D 圣诞花环 |
| **🫰 单手比心** | 爱心 · `HEART` | 中指/无名指/小指收拢、拇指与食指上方交叉比心，切换为玫瑰金 3D 爱心 |

> 点击底部「**手势预览**」（或按 `V`）可打开右上角实时骨骼识别浮窗，方便观察当前手势状态。

### 鼠标 / 触屏 / 键盘操作

- **拖拽画面**：360° 旋转观赏；**滚轮**：缩放镜头景深
- **点击照片**：放大查看该张照片，再次点击退出聚焦
- **快捷键**：`1` 合拢圣诞树 / `2` 散开星云 / `3` 或 `Space` 凝视照片 / `4` 圣诞花环 / `5` 玫瑰金爱心 / `M` 开关音乐 / `V` 开关手势预览 / `H` 隐藏界面 UI

---

## 🖼️ 上传照片与导出独立礼物版

1. 点击底部 **`+ 上传照片`**，可一次多选本地照片（首次上传会自动替换默认的 6 张节日卡片）；
2. 照片仅在浏览器本地处理，**不会上传到任何服务器**；
3. 点击 **`导出 Base64 版`**，会自动将当前所有已上传照片以 Base64 内嵌进新的单文件 HTML 并下载，方便作为独立圣诞礼物分享。

---

## 📁 项目结构

```text
.
├── 圣诞树new.html   # 核心单文件应用（Three.js 3D 场景 + Shader + MediaPipe 手势识别 + UI）
├── index.html       # 入口重定向页（便于 GitHub Pages / 静态服务直接访问）
├── .gitignore       # 忽略本地图片目录与隐私导出文件，确保不推送个人照片
└── README.md        # 项目说明文档
```

---

## ⚠️ 使用注意事项与限制

| 限制项 | 原因说明 | 建议方案 |
| :--- | :--- | :--- |
| **首次加载需联网** | Three.js 与 MediaPipe 模型通过 CDN 加载 | 保持网络畅通，首次加载后浏览器会缓存资源 |
| **摄像头需要 HTTPS / localhost** | 浏览器安全策略限制非安全上下文调用摄像头 | 本地用 `localhost`，线上/手机端用 GitHub Pages 等 HTTPS 访问 |
| **微信内置浏览器直接打开本地 HTML** | 微信对本地 HTML 预览限制 WebGL 与 ES Module | 部署为 HTTPS 链接后在微信/系统浏览器中打开 |
| **大量高分辨率照片** | 每张照片会创建独立 WebGL 纹理并计入导出体积 | 建议上传 **10–30 张**，视觉疏密与渲染流畅度最佳 |

---

## 🙏 致谢与灵感来源

- 圣诞花环与 3D 参数爱心几何构型参考自 [Iris-change/shiguang-christmas-tree](https://github.com/Iris-change/shiguang-christmas-tree)
- 3D 渲染由 [Three.js](https://threejs.org/) 驱动，实时手势识别由 [MediaPipe Hand Landmarker](https://developers.google.com/mediapipe/solutions/vision/hand_landmarker) 驱动
