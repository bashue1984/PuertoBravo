《布拉沃港·沥青法则》服务器（Linux、Mac、NAS、树莓派与 Docker）

本文件夹包含在非 Windows 机器上搭建服务器所需的全部内容，无需游戏本体。
将整个文件夹复制到目标机器，可自行命名，例如 puertobravo。

文件夹内容：

- servidor：服务器代码。只需 Python 3.8 或更高版本，无需安装其他东西。
- servidor.conf.ejemplo：所有选项及说明。将其复制为 servidor.conf，再按需修改。
- arrancar.sh、parar.sh 和 estado.sh：用于在后台启动、停止和查看运行状态。
- reiniciar.sh：通知玩家后停止，并重新启动。更新后应使用此脚本。
- puertobravo.service：用于通过 systemd 随系统启动；文件内说明了安装方法。
- Dockerfile、docker-compose.yml 和 entrada_docker.sh：用于通过 Docker 搭建。

最简方式（使用 Python）：

    python3 -m servidor --ejemplo      生成 servidor.conf
    python3 -m servidor                启动服务器；可在控制台输入命令，ayuda 会列出全部命令

后台运行：

    sh arrancar.sh        sh estado.sh        sh parar.sh        sh reiniciar.sh

使用 Docker：

    docker compose up -d --build

英文命令：自 1.7.3 版起，每条命令都同时支持西班牙语和英语：ayuda 或 help、jugadores 或
players、expulsar 或 kick、vetar 或 ban、actualizar 或 update、reiniciar 或 restart、
apagar 或 shutdown、renombrar 或 rename，其余同理。

在不把玩家踢回菜单的情况下更新服务器：

此处的服务器不随游戏自动更新：用新版游戏中的 servidor 文件夹替换旧文件夹，然后重启。
若使用更新命令重启，而不是直接中断，服务器会以倒计时通知玩家，等待玩家游戏保存，保存全部数据，
并在关闭时说明原因。游戏会等待，并在服务器重新启动后自动进入，每位玩家都留在原处。以下任一方式均可：

    sh reiniciar.sh                         通知、停止并重新启动
    python3 -m servidor --actualizar        请求其通知后停止；随后由你、systemd 或 Docker 启动
    actualizar                              同一命令，可在其控制台输入；管理员也可在游戏聊天中
                                            加斜杠输入。reiniciar 表示因维护而重启
    在数据文件夹中放置 parar.txt，内容为 actualizar：服务器每秒检查一次

以此方式停止时，程序以代码 75 退出。随附的 systemd 服务和 docker-compose.yml 会自动重新启动。
倒计时由 parada_aviso 选项控制，默认为 20 秒。若由系统停止（systemctl stop、docker compose down、parar.sh），
服务器同样会通知这是重启，但没有倒计时。

完整的分步指南位于游戏 servidor 文件夹中的 documentacion_zh.html。
第 18、19 节说明 1.7.1 版的新内容：金钱上限与委托、角色扮演频道，以及车辆电台。
第 17 节说明如何在同一服务器上混合不同游戏版本：除非设置最低版本，否则不会因版本不同而拒绝任何人，
服务器会以统一数值为所有玩家裁定。第 20 节说明如何更新服务器。

语言：服务器控制台和日志使用系统语言（LANG 变量）：系统为西班牙语时使用西班牙语，否则使用英语。
可通过 servidor.conf 的 idioma 选项（auto、es、en）或 PUERTOBRAVO_IDIOMA 变量指定。
玩家听到的内容不受此影响：服务器以西班牙语发送，各客户端用自己的语言播报，
因此同一服务器上可以有使用不同语言的玩家。
