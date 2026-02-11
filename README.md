# SIP502 工具套件 - 完整使用指南

本文档是 SIP502 C 代码分析与 IP 核生成工具的官方使用手册。它将引导用户完成从设置 Docker 环境到执行完整的代码处理和 IP 核生成工作流的每一个步骤。

## 第 1 部分：Docker 环境准备与管理

为了保证工具链在一致和可靠的环境中运行，我们使用 Docker 容器。以下步骤将指导您如何启动和管理 sip502-env 容器。

### 先决条件

- Docker 已成功安装在您的宿主机（Host OS）上并正在运行。

### 1.1 启动并创建容器（首次运行）

此命令会从 sip502-image:latest 镜像创建一个名为 sip502-env 的容器，并设置好文件挂载，以便您在容器内外轻松共享文件。

打开您的宿主机终端（如 PowerShell, CMD, Bash 或 iTerm），执行以下命令：



```
docker run -it -d --name sip502-env \
    -v /path/on/your/host/projects:/data/projects \
    -v /path/on/your/host/output:/data/output \
    sip502-image:latest
```

**命令参数详解:**

- -it: 以交互模式运行容器。
- -d: 在后台（detached mode）运行容器。
- --name sip502-env: 为容器指定一个固定的名称，方便后续操作。
- -v ... (volume mount): 这是**文件挂载**的关键。它将您宿主机上的目录映射到容器内部的目录。**/path/on/your/host/projects**: **请替换**为您宿主机上存放 C 项目的目录的**绝对路径**。**Windows 示例**: D:/my_c_projects**Linux/macOS 示例**: ~/my_c_projects**/data/projects**: 容器内部的目录，用于存放输入的 C 项目。**请勿修改**。**/path/on/your/host/output**: **请替换**为您宿主机上用于接收生成结果的目录的**绝对路径**。**Windows 示例**: D:/sip502_output**Linux/macOS 示例**: ~/sip502_output**/data/output**: 容器内部的目录，用于存放输出结果。**请勿修改**。
- sip502-image:latest: 指定要使用的 Docker 镜像。

### 1.2 进入容器的交互式环境

容器在后台运行后，您需要进入其内部来执行工具脚本。

```
docker exec -it sip502-env /bin/bash
```

执行后，您的终端提示符会改变，表明您现在正处于容器的 bash 环境中。

### 1.3 容器的日常管理

- **停止容器**:`docker stop sip502-env`
- **重新启动已停止的容器**:`docker start sip502-env`（启动后，仍需使用 docker exec 命令进入）
- **删除容器 (注意：此操作不可逆)**:`docker rm -f sip502-env`

------

## 1.4 更新工具镜像

 当工具发布新版本（例如，修复了错误或增加了新功能）时，您需要按照以下步骤更新 Docker 镜像。此过程会替换旧的容器和镜像。 **重要提示**: 此流程会删除旧的容器，但由于您的项目文件和输出结果都通过 `-v` 参数挂载在宿主机上，所以**您的数据是安全的，不会丢失**。 

**第 1 步：停止并删除旧的容器** 

首先，您必须在宿主机终端中停止并删除当前正在运行的 `sip502-env` 容器。

```cmd
docker stop sip502-env
docker rm sip502-env
```

**第 2 步：从 .tar 文件加载新镜像** 

您会收到一个名为 `sip502-image.tar` 的新镜像文件。使用 `docker load` 命令将其导入到您本地的 Docker 镜像库中。

```cmd
docker load -i /path/to/your/sip502-image.tar
```

请将 `/path/to/your/sip502-image.tar` 替换为您收到的新镜像文件的**实际路径**。

执行此命令后，旧的 `sip502-image:latest` 镜像会被新的版本覆盖。 

**第 3 步：重新创建容器** 

使用与**首次运行时完全相同**的 `docker run` 命令来创建一个基于新镜像的新容器。这样可以确保您的文件挂载设置保持不变。

```cmd
docker run -it -d --name sip502-env \
    -v /path/on/your/host/projects:/data/projects \
    -v /path/on/your/host/output:/data/output \
    sip502-image:latest
```

更新完成！新的 `sip502-env` 容器现在已经基于最新的镜像运行。您可以像往常一样使用 `docker exec -it sip502-env /bin/bash` 进入容器，并从第 2 部分开始执行标准工作流。



## 第 2 部分：IP 核生成标准工作流

当您通过 docker exec 进入容器的交互式环境后，请严格按照以下步骤执行工具链。

**重要提示**:

- 所有工具脚本都位于容器的 /app/SIP_502_v1.0/ 目录中。
- 以下所有命令中的文件路径都**基于容器内部的 /data 挂载点**。

### **第 1 步：展平项目文件结构**

1. **准备目录**: 假设您要分析的项目位于 /data/projects/SAMCode_V1.00/。我们将在旁边创建一个用于存放展平后文件的新目录，例如 /data/projects/SAMCode_V1.00_flat/。

2. **运行脚本**:
   在容器的终端中，执行以下命令：

   ```cmd
   python /app/SIP_502_v1.0/flatten_source_files.py /data/projects/SAMCode_V1.00/ /data/projects/SAMCode_V1.00_flat/
   ```

   

### **第 2 步：将文件编码转换为 UTF-8（预处理）**

**运行脚本**:
在容器的终端中，对上一步生成的目录执行原地编码转换。

```
python /app/SIP_502_v1.0/encoding_converter/convert_to_utf8.py /data/projects/SAMCode_V1.00_flat/
```

### **第 3 步：生成common.h**

1. **运行脚本**:
   在容器的终端中，执行以下命令，将提取的宏和enum输出到源文件目录中：

```cmd
python /app/SIP_502_v1.0/create_common_h.py /data/projects/SAMCode_V1.00_flat/ -o /data/output/SAMCode_V1.00_flat/
```

1. **检查结果**:
   一个名为 common.h 的文件会出现在 /data/output/SAMCode_V1.00_flat/ 目录中。

### **第 4 步：运行核心分析工具生成 IP 核**

核心分析工具有两种运行模式：可以为一组指定的函数生成 IP 核，也可以自动发现项目中的所有函数并为它们全部生成 IP 核。

#### 1. **运行命令 (两种模式)**

**模式一：为指定的函数生成 IP 核**

这是标准用法，当您明确知道要打包哪些函数时使用。

```cmd
python /app/SIP_502_v1.0/app.py --root-dir /data/projects/SAMCode_V1.00_flat/ --ip-functions Inputproceed ModeControl --output-dir /data/output
```

**模式二：自动发现并处理项目中的所有函数**

当您希望一次性处理项目中的所有函数，或者不确定所有函数名称时，可以使用 ALL_FUNCTION 关键字。

```cmd
python /app/SIP_502_v1.0/app.py --root-dir /data/projects/SAMCode_V1.00_flat/ --ip-functions ALL_FUNCTION --output-dir /data/output
```

> **注意**：使用 ALL_FUNCTION 模式时，工具会首先扫描并列出所有找到的函数，然后会**在终端提示您输入 y 进行确认**。这是一个交互式步骤，请确保您在运行时可以进行输入。

#### 2. **参数说明**

1. --root-dir: **必须**指向我们在第 3 步中处理好的项目目录。
2. --ip-functions:在**模式一**中，列出您希望提取为一个或多个 IP 核的函数名，用空格隔开。在**模式二**中，使用特殊的关键字 ALL_FUNCTION 来触发全项目函数扫描模式。
3. --output-dir: **必须**指定为 /data/output，以确保生成的文件被正确地输出到我们挂载的目录中，从而出现在您的宿主机上。

#### 3. **查看结果**

命令执行成功后，所有生成的 IP 核文件将保存在容器内的 /data/output 目录中。由于文件挂载，这些文件会**自动出现在您宿主机的 /path/on/your/host/output 目录中**。

### **第 5 步：将输出文件转换回 GB2312（可选）**

如果需要，您可以对输出结果进行编码转换。

1. **运行脚本**:
   在容器的终端中，对 /data/output 目录执行转换：

   ```cmd
   python /app/SIP_502_v1.0/encoding_converter/convert_to_gb2312.py /data/output
   ```

   

2. 转换后的文件同样会实时同步到您宿主机的输出目录中。

------



至此，完整的工具链流程已全部结束。您可以在宿主机上指定的输出文件夹中找到最终生成的 IP 核文件。
