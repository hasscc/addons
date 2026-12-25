# 裹迹 GuoTrace

[裹迹 GuoTrace](https://github.com/bilezhou/guotrace-docker) 把多个账号的快递集中到一个页面，支持菜鸟、淘宝、京东、拼多多、丰巢和小米快递，可查看待取件、取件码和物流轨迹，并可接入 Home Assistant 做侧边栏地图与到站提醒。

本加载项基于上游 `guotrace-docker` `v0.4.1`（`docker/` 子目录）打包，构建时从上游仓库下载源码，额外支持 Home Assistant ingress 面板，并在应用内加入兼容 ingress 的路径与 Cookie 处理。

## 配置

- `admin_code`（可选）：网页管理访问码。留空时首次启动自动生成，并只在加载项日志中显示一次；首次解锁时也可在网页里自行设置访问码，遗失后在此填写新访问码并重启加载项即可覆盖。
- `interval`：定时同步间隔，单位分钟，默认 `30`，范围 `15–1440`。
- `bind_ip`（可选）：Home Assistant 所在主机的局域网 IPv4 地址。使用 ingress 面板时可留空；如需直连 `https://<主机IP>:18445/` 或安装「裹迹 Docker」HA 连接器，请填写实际访问该主机的局域网 IP。

## 使用

1. 安装并启动本加载项，在日志中保存首次生成的管理访问码。
2. 在 HA 侧边栏或加载项页面点击 GuoTrace 打开管理页面；或访问 `https://<HA主机IP>:18445/`（需在配置中填写 `bind_ip`）。
3. 在「账号管理」添加快递平台账号并同步。
4. 如需 HA 传感器、地图卡片和提醒蓝图：在 GuoTrace 的「账号管理 → 接入 HA」生成只读令牌，下载 `guotrace_bridge` 连接器，将 `custom_components/guotrace_bridge` 放入 HA 配置目录的 `custom_components/`，重启 HA 后搜索「裹迹 Docker」集成，填写 `https://<HA主机IP>:18445` 和只读令牌。

> 应用默认每 30 分钟同步一次；打开「官网扫码/网页登录」会启动 Chromium，建议 HA 主机至少预留 1GB 可用内存。首次连接使用自签名证书，可在日志中核对 `GuoTrace HTTPS SHA256` 指纹。
