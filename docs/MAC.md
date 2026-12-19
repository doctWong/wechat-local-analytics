# Apple Silicon 本地版

在项目根目录运行。当前机器已编译，使用 Python 3.12+、Go 1.26.5 和实验性的 SQLCipher 4.20.0（项目内 lib/libWCDB.dylib，依赖 Homebrew openssl@4）。二进制文件不入库。重新构建可用 Go 执行 `go build -o .mac/wechat-cli ./cmd/wechat-cli`，可用 WECHAT_CLI_WCDB_LIB 指定可信的 ARM64 WCDB 动态库。

1. 用 ⌘Q 退出微信后运行 `./wetrace snapshot`。默认查找微信容器下 xwechat_files 的唯一账号。多账号时输入序号选择，回车取消。也可用 `./wetrace snapshot --suffix 账号尾号` 或 `./wetrace snapshot "/账号目录的完整路径"`，该目录应包含 db_storage。
2. 运行 `./wetrace doctor`。顶层 ok 仅代表诊断成功。若 status.blocked_by 为 key_config_missing，离线环境没有可用的数据库访问配置。副本只复制数据库，不获取密钥。已有授权且匹配账号的 CLI 状态目录可通过 WETRACE_OFFLINE_STATE_DIR 指定。
3. status.capabilities.sessions 为 true 后用 `./wetrace sessions --limit 5` 验证。其他命令见 `./wetrace --help`。

默认副本存放于 ~/Library/Application Support/Wetrace/snapshot。更新时先在同一终端执行
`export WETRACE_OFFLINE_DB_ROOT="$HOME/Library/Application Support/Wetrace/$(date +%Y%m%d-%H%M%S)"`，再重复以上步骤。每次完整复制，旧副本保留。请勿上传副本或配置。
