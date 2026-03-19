import requests
import json
import os
import re
import sys
import time
import subprocess

# 替换为火山方舟的配置
URL = "https://ark.cn-beijing.volces.com/api/coding/v1/chat/completions" 
API_KEY = "48fb7d61-58aa-4e2c-9fea-70169a418d5b"  # 替换为你的火山方舟密钥
MODEL = "ark-code-latest"

# ---------- 工具函数 ----------
def write_file(file_path, content):
    """写入内容到文件（覆盖）"""
    try:
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return {"success": True, "message": f"文件已保存：{file_path}"}
    except Exception as e:
        return {"success": False, "message": f"写入失败：{str(e)}"}

def read_file(file_path):
    """读取文件内容"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return {"success": True, "content": content}
    except Exception as e:
        return {"success": False, "message": f"读取失败：{str(e)}"}

def run_command(cmd):
    """运行系统命令（安全限制版）"""
    allowed_commands = ["python", "dir", "ls", "echo", "type", "cat", "pwd", "cd"]
    cmd_name = cmd.split()[0]
    if cmd_name not in allowed_commands:
        return {"success": False, "message": f"命令 '{cmd_name}' 不在安全白名单中，不允许执行"}
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
        output = result.stdout + result.stderr
        return {"success": True, "output": output}
    except subprocess.TimeoutExpired:
        return {"success": False, "message": "命令执行超时"}
    except Exception as e:
        return {"success": False, "message": f"执行出错：{str(e)}"}

# ---------- 工具描述列表 ----------
tools = [
    {
        "name": "write_file",
        "description": "将内容写入指定文件（如果文件已存在会覆盖）",
        "parameters": {"file_path": "要写入的文件路径", "content": "要写入的内容"}
    },
    {
        "name": "read_file",
        "description": "读取指定文件的内容",
        "parameters": {"file_path": "要读取的文件路径"}
    },
    {
        "name": "run_command",
        "description": "运行系统命令（限安全命令）",
        "parameters": {"cmd": "要运行的命令"}
    }
]

def ask_ai_with_tools(prompt, history=None):
    """调用AI，并让它可以使用工具"""
    messages = history or []
    messages.append({"role": "user", "content": prompt})
    
    system_prompt = """你是一个能写代码并操作文件的AI助手。你可以使用以下工具：

1. write_file：将内容写入指定文件（如果文件已存在会覆盖）
   参数：{"file_path": "文件路径", "content": "文件内容"}

2. read_file：读取指定文件的内容
   参数：{"file_path": "文件路径"}

3. run_command：运行系统命令（限安全命令，如python、dir、ls、echo、type、cat等）
   参数：{"cmd": "要运行的命令"}

当用户请求需要调用工具时，请严格按以下格式输出（不要添加额外文字）：
<tool>工具名</tool>
<parameters>
{{ 参数JSON }}
</parameters>

如果不需要调用工具，直接输出普通回答。
"""
    
    full_messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": prompt}
    ]
    
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "model": MODEL,
        "messages": full_messages,
        "temperature": 0.7
    }
    
    max_retries = 3
    for attempt in range(max_retries):
        try:
            r = requests.post(URL, headers=headers, json=data, timeout=60)
            if r.status_code == 200:
                result = r.json()
                return result['choices'][0]['message']['content']
            elif attempt < max_retries - 1:
                print(f"第{attempt+1}次请求失败 (HTTP {r.status_code})，2秒后重试...")
                time.sleep(2)
            else:
                return f"请求失败，状态码：{r.status_code}"
        except Exception as e:
            if attempt < max_retries - 1:
                print(f"第{attempt+1}次请求异常：{e}，2秒后重试...")
                time.sleep(2)
            else:
                return f"出错：{str(e)}"

def parse_tool_call(response):
    """解析AI输出，判断是否有工具调用"""
    tool_pattern = r'<tool>(.*?)</tool>.*?<parameters>(.*?)</parameters>'
    match = re.search(tool_pattern, response, re.DOTALL)
    if match:
        tool_name = match.group(1).strip()
        params_str = match.group(2).strip()
        try:
            params = json.loads(params_str)
            return tool_name, params
        except:
            return None, None
    return None, None

def execute_tool(tool_name, params):
    """执行工具"""
    if tool_name == "write_file":
        file_path = params.get("file_path")
        content = params.get("content")
        if file_path and content is not None:
            return write_file(file_path, content)
    elif tool_name == "read_file":
        file_path = params.get("file_path")
        if file_path:
            return read_file(file_path)
    elif tool_name == "run_command":
        cmd = params.get("cmd")
        if cmd:
            return run_command(cmd)
    return {"success": False, "message": "工具调用参数错误"}

# ---------- 主程序 ----------
if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--task":
        # 一次性任务模式
        task = sys.argv[2]
        response = ask_ai_with_tools(task)
        print(response)
        sys.exit(0)

    # 原有的交互模式
    print("👷 程序员小A（自动保存版）已启动，等待任务...")
    print("提示：如需输入多行文本，请以 \"\"\" 开头，以 \"\"\" 结束。")
    history = []
    while True:
        try:
            user_input = input("你：")
            if user_input.lower() in ["退出", "exit", "quit"]:
                print("👋 小A下班了，明天见。")
                break

            # 自动修复模式标志（可保留，但监工模式下不用）
            auto_fix = False
            if "自动修复" in user_input:
                auto_fix = True

            response = ask_ai_with_tools(user_input, history)
            print("小A：", response)

            tool_name, params = parse_tool_call(response)
            if tool_name:
                print(f"🔧 小A调用工具：{tool_name}")
                result = execute_tool(tool_name, params)
                print("工具执行结果：", result.get("message", result.get("output", "")))

                if auto_fix and tool_name == "write_file":
                    file_path = params.get("file_path")
                    if file_path and file_path.endswith(".py"):
                        run_cmd = f"python {file_path}"
                        run_result = run_command(run_cmd)
                        output = run_result.get("output", "")
                        if "Error" in output or "Exception" in output:
                            print("⚠️ 代码运行出错，尝试自动修复...")
                            fix_prompt = f"我写的代码运行出错，错误信息如下：\n{output}\n请修复代码，只输出修复后的完整代码。"
                            fix_response = ask_ai_with_tools(fix_prompt, history)
                            fixed_code = fix_response.strip()
                            write_result = write_file(file_path, fixed_code)
                            print("修复结果：", write_result.get("message"))
                        else:
                            print("✅ 代码运行成功！")

                history.append({"role": "assistant", "content": response})
                history.append({"role": "user", "content": f"工具执行结果：{result.get('message', result.get('output', ''))}"})
            else:
                history.append({"role": "assistant", "content": response})
        except KeyboardInterrupt:
            print("\n👋 小A下班了，明天见。")
            break
        except Exception as e:
            print(f"发生错误：{e}")