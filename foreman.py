print("桀桀桀,监工来上班啦!!!")
import subprocess
import sys
import os
import re
import time
import json
from pathlib import Path

# ---------- 配置 ----------
TASKS_FILE = "TASKS.md"
WORKER_SCRIPT = "worker_programmer.py"  # 小a脚本名
MAX_RETRIES = 3  # 最大修复尝试次数
NOTIFY = True  # 是否开启通知（可选）

# ---------- 通知模块（以 PushPlus 为例，可选）----------
try:
    import requests

    # 从环境变量读取 PUSHPLUS_TOKEN，请在系统环境变量中设置
    PUSHPLUS_TOKEN = os.getenv("PUSHPLUS_TOKEN")
except ImportError:
    PUSHPLUS_TOKEN = None
    print("⚠️ 未安装 requests，通知功能不可用。如需使用，请运行 pip install requests")


def pushplus_notify(title, content):
    if not PUSHPLUS_TOKEN:
        return
    try:
        url = "http://www.pushplus.plus/send"
        data = {"token": PUSHPLUS_TOKEN, "title": title, "content": content}
        requests.post(url, json=data, timeout=5)
    except Exception as e:
        print(f"通知发送失败：{e}")


# ---------- 读取任务 ----------
def read_next_task():
    """从 TASKS.md 中解析“下一步”任务"""
    if not os.path.exists(TASKS_FILE):
        print(f"❌ 找不到 {TASKS_FILE}，请先创建。")
        return None
    with open(TASKS_FILE, 'r', encoding='utf-8') as f:
        content = f.read()
    # 寻找 "下一步：" 后面的内容（直到换行）
    match = re.search(r'下一步：\s*(.*?)(?:\n|$)', content)
    if not match:
        print("❌ TASKS.md 中没有找到“下一步”标记。")
        return None
    return match.group(1).strip()


def update_tasks(completed_task, next_task, blocked=None):
    """更新 TASKS.md，将完成的任务移动到已完成，设置下一步"""
    content = f"""# 项目进度

已完成：
- {completed_task}

未完成：
- （可根据需要列出）

下一步：
{next_task}

"""
    if blocked:
        content += f"阻塞问题：\n{blocked}\n"
    with open(TASKS_FILE, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"📝 任务进度已更新。")


# ---------- 调用小a执行任务 ----------
def ask_a(task_desc):
    """调用小a（一次性模式）执行任务，返回输出"""
    cmd = [sys.executable, WORKER_SCRIPT, "--task", task_desc]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300, check=False)
        if result.returncode != 0:
            print(f"❌ 小a执行失败：{result.stderr}")
            return None
        return result.stdout.strip()
    except subprocess.TimeoutExpired:
        print("❌ 小a执行超时（5分钟）")
        return None
    except Exception as e:
        print(f"❌ 调用小a异常：{e}")
        return None

def call_cd(question):
    import subprocess
    import sys
    try:
        # Windows 需要尝试带扩展名的文件名，因为它不会自动解析
        if sys.platform.startswith('win'):
            candidates = [['claude'], ['claude.cmd'], ['claude.exe'],
                         [r'C:\Users\86182\AppData\Roaming\npm\claude.cmd'],
                         [r'C:\Users\86182\AppData\Roaming\npm\claude']]
        else:
            candidates = [['claude']]

        # 逐个尝试找到可用的 claude 命令
        last_error = None
        for cmd in candidates:
            try:
                result = subprocess.run(
                    cmd,
                    input=question,
                    text=True,
                    capture_output=True,
                    timeout=120
                )
                # 能执行就返回结果
                if result.returncode == 0 or result.stdout:
                    return result.stdout.strip()
            except FileNotFoundError:
                last_error = f"找不到命令: {cmd[0]}"
                continue
            except Exception as e:
                last_error = str(e)
                continue

        # 所有尝试都失败了
        print(f"❌ CD调用失败，所有尝试都找不到可执行文件: {last_error}")
        return None
    except Exception as e:
        print(f"❌ CD调用异常：{e}")
        return None

# ---------- 知识库 ----------
def add_to_knowledge(error_msg, fixed_code):
    """将成功的修复记录添加到知识库中（可选）"""
    kb_file = "knowledge_base.json"
    if os.path.exists(kb_file):
        try:
            with open(kb_file, 'r', encoding='utf-8') as f:
                kb = json.load(f)
        except:
            kb = []
    else:
        kb = []

    kb.append({
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "error": error_msg,
        "solution": fixed_code
    })

    with open(kb_file, 'w', encoding='utf-8') as f:
        json.dump(kb, f, ensure_ascii=False, indent=2)
    print(f"📚 已添加到知识库")


def search_knowledge(error_msg, top_n=3):
    """根据错误信息在知识库中搜索相似的解决方案

    参数:
        error_msg: 当前错误信息
        top_n: 返回最相似的前 N 条结果

    返回:
        列表，每个元素包含错误信息和解决方案，如果知识库不存在或搜索失败返回空列表
    """
    kb_file = "knowledge_base.json"
    if not os.path.exists(kb_file):
        return []

    try:
        with open(kb_file, 'r', encoding='utf-8') as f:
            kb = json.load(f)
    except Exception as e:
        print(f"⚠️ 读取知识库失败：{e}")
        return []

    if not kb:
        return []

    # 简单的基于关键词匹配的搜索
    # 将错误信息分词，计算匹配度
    import re
    keywords = set(re.findall(r'[a-zA-Z0-9_]+', error_msg.lower()))

    scored = []
    for entry in kb:
        kb_error = entry.get('error', '').lower()
        kb_words = set(re.findall(r'[a-zA-Z0-9_]+', kb_error))
        # 计算交集大小作为分数
        overlap = len(keywords.intersection(kb_words))
        scored.append((overlap, entry))

    # 按分数降序排序
    scored.sort(key=lambda x: x[0], reverse=True)

    # 返回分数 > 0 的前 top_n 条
    results = [entry for score, entry in scored if score > 0][:top_n]
    if results:
        print(f"🔍 在知识库中找到 {len(results)} 条相似错误记录")
        for i, entry in enumerate(results, 1):
            print(f"  {i}. {entry['error'][:80]}...")
    return results


# ---------- 测试文件 ----------
def test_file(file_path):
    """运行指定Python文件，返回 (成功, 输出/错误)"""
    try:
        result = subprocess.run([sys.executable, file_path], capture_output=True, text=True, timeout=30)
        if result.returncode == 0 and not result.stderr:
            return True, result.stdout
        else:
            return False, result.stderr or result.stdout
    except subprocess.TimeoutExpired:
        return False, "执行超时"
    except Exception as e:
        return False, str(e)


def extract_code(text):
    """从小a回复中提取代码，支持多种格式"""
    if not text:
        return ""

    # 1. 优先从 <write_file> 标签中提取 content
    import re
    import json
    tool_pattern = r'<tool>write_file</tool>\s*<parameters>(.*?)</parameters>'
    match = re.search(tool_pattern, text, re.DOTALL)
    if match:
        try:
            params_json = match.group(1)
            params = json.loads(params_json)
            if "content" in params:
                # 将转义的换行符还原
                content = params["content"].replace('\\n', '\n')
                return content.strip()
        except Exception as e:
            print(f"⚠️ 提取 write_file content 失败：{e}")

    # 2. 尝试提取 ```python 代码块
    pattern = r'```(?:python)?\n(.*?)(?:```|$)'
    match = re.search(pattern, text, re.DOTALL)
    if match:
        return match.group(1).strip()

    # 3. 如果都没有，返回原文本（可能是纯代码）
    return text.strip()


# ---------- 修复循环 ----------
def fix_cycle(file_path, error_msg):
    """让小a先尝试修复，如果多次失败再请求CD专家协助"""
    original_error_msg = error_msg  # 保存原始错误信息（用于知识库）
    current_error = error_msg

    # 先让小a尝试修复 MAX_RETRIES 次
    for attempt in range(MAX_RETRIES):
        print(f"\n🔄 小a修复尝试 {attempt + 1}/{MAX_RETRIES}...")

        # 读取当前代码（带异常处理）
        code = None
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                code = f.read()
        except Exception as e:
            print(f"❌ 读取当前文件失败：{e}")
            continue

        # 构建提问给小a
        task_desc = f'''请修复以下Python代码中的错误。只输出修复后的完整代码，不要额外解释。

错误信息：
{current_error}

当前代码：

```python
{code}
```
'''
        a_response = ask_a(task_desc)
        fixed_code = None
        if a_response:
            fixed_code = extract_code(a_response)

        if not fixed_code:
            print(f"❌ 尝试 {attempt + 1}：小a未返回有效代码")
            continue

        # 写入修复后的代码
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(fixed_code.strip() + '\n')
            print(f"✅ 小a修复完成 (尝试 {attempt + 1}/{MAX_RETRIES})，重新测试...")
            ok, output = test_file(file_path)
            if ok:
                print("🎉 小a修复成功！")
                with open(file_path, 'r', encoding='utf-8') as f:
                    final_code = f.read()
                add_to_knowledge(original_error_msg, final_code)
                return True
            else:
                print(f"❌ 小a修复后仍失败 (尝试 {attempt + 1}/{MAX_RETRIES})")
                current_error = output
        except Exception as e:
            print(f"❌ 写入修复代码失败：{e}")

    # 小a多次失败后，请求CD协助一次
    print(f"\n👷 小a {MAX_RETRIES} 次尝试失败，请求CD专家协助...")

    # 读取当前代码（带异常处理）
    code = None
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            code = f.read()
    except Exception as e:
        print(f"❌ 读取当前文件失败：{e}")
        code = ""

    # 构建提问给CD
    cd_question = f'''请分析问题并给出修复后的完整代码。只输出代码，不要额外解释。

错误信息：
{current_error}

当前代码：

```python
{code}
```
'''
    cd_answer = call_cd(cd_question)
    fixed_code = None
    if cd_answer:
        match = re.search(r'```python\n(.*?)\n```', cd_answer, re.DOTALL)
        if match:
            fixed_code = match.group(1)
        else:
            # 如果没匹配到格式，直接用整个回答
            fixed_code = cd_answer

    if fixed_code is None:
        print("❌ CD未返回有效代码")
    else:
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(fixed_code.strip() + '\n')
            print("✅ CD修复完成，重新测试...")
            ok, output = test_file(file_path)
            if ok:
                print("🎉 CD修复成功！")
                with open(file_path, 'r', encoding='utf-8') as f:
                    final_code = f.read()
                add_to_knowledge(original_error_msg, final_code)
                return True
            else:
                print("❌ CD修复后仍失败")
                current_error = output
        except Exception as e:
            print(f"❌ 写入CD修复代码失败：{e}")

    # CD也失败，生成求助文件
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            code_content = f.read()
    except Exception as e:
        code_content = f"无法读取文件内容: {e}"

    help_msg = f"""🤖 专家求助请求
文件：{file_path}
错误信息：
{current_error[:500]}
当前代码内容：

```python
{code_content}
```

请提供下一步修复指令。
"""
    try:
        with open("求助请求.txt", "w", encoding='utf-8') as f:
            f.write(help_msg)
        print(f"📢 {MAX_RETRIES} 次小a尝试 + 1次CD尝试均失败，求助信息已写入 求助请求.txt，请将此文件内容发送给专家。")
    except Exception as e:
        print(f"❌ 写入求助文件失败：{e}")
    return False


# ---------- 主流程 ----------
def main():
    print("👷 监工启动，读取任务...")
    task = read_next_task()
    if not task:
        return

    print(f"下一步任务：{task}")

    # 判断任务类型：是否包含"保存到"关键词
    if '保存到' in task:
        # ========== 代码生成类任务：原有逻辑 ==========
        print("📝 执行代码生成任务...")
        # 从任务中提取文件路径
        file_match = re.search(r'保存到\s+([^\s]+)', task)
        if not file_match:
            print("❌ 任务描述中未找到保存路径，请按格式书写，例如：'写爬虫，保存到 crawler/gov.py'")
            return
        file_path = file_match.group(1)

        # 确保目录存在
        os.makedirs(os.path.dirname(file_path), exist_ok=True)

        # 调用小a生成代码
        print("🤖 让小a生成代码...")
        response = ask_a(task)
        print("【DEBUG】小a原始响应是否为空：", response is None)
        if response:
            print("【DEBUG】小a响应长度：", len(response))
            print("【DEBUG】小a响应前200字符：", response[:200])
        else:
            print("【DEBUG】小a未返回任何内容")
            return

        code = extract_code(response)
        print("【DEBUG】提取后的代码长度：", len(code))
        print("【DEBUG】提取后的代码前200字符：", code[:200])
        print("【DEBUG】将要保存到文件：", file_path)

        # 确保目录存在
        os.makedirs(os.path.dirname(file_path), exist_ok=True)

        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(code)
            print(f"✅ 文件写入成功：{file_path}")
            # 验证文件是否真的存在
            if os.path.exists(file_path):
                print(f"✅ 文件存在，大小：{os.path.getsize(file_path)} 字节")
            else:
                print(f"❌ 文件写入后不存在（异常）")
        except Exception as e:
            print(f"❌ 文件写入异常：{e}")
            return

        # 测试代码
        print("🧪 测试代码...")
        ok, output = test_file(file_path)
        if ok:
            print("✅ 代码一次通过！")
            update_tasks(task, "请填写下一个任务")
            if NOTIFY:
                pushplus_notify("AI风向标任务完成", f"任务“{task}”已成功完成。")
        else:
            print(f"❌ 测试失败：{output[:200]}...")
            success = fix_cycle(file_path, output)
            if success:
                print("✅ 修复后测试通过！")
                update_tasks(task, "请填写下一个任务")
                if NOTIFY:
                    pushplus_notify("AI风向标任务完成", f"任务“{task}”经自动修复后成功完成。")
            else:
                print("😥 修复失败，请手动介入。")
                update_tasks(task, task, blocked="自动修复失败，需人工检查")
                if NOTIFY:
                    pushplus_notify("AI风向标任务失败", f"任务“{task}”自动修复失败，请手动检查。")
    else:
        # ========== 操作类任务：直接调用CD ==========
        print("🛠️ 执行操作类任务...")
        # 调用CD，传入整个任务描述
        cd_result = call_cd(task)
        # 打印CD返回结果（用于调试）
        if cd_result:
            print("\n【DEBUG】CD 返回结果：")
            print("-" * 60)
            print(cd_result)
            print("-" * 60)
            # 操作类任务默认认为成功，更新任务进度
            update_tasks(task, "请填写下一个任务")
            if NOTIFY:
                pushplus_notify("AI风向标操作完成", f"操作任务“{task}”已执行完成。")
            print("\n✅ 操作类任务执行完成！")
        else:
            # CD调用失败，打印错误并退出
            print("❌ CD调用失败，无法完成操作类任务")
            update_tasks(task, task, blocked="CD调用失败，请重试或手动执行")
            if NOTIFY:
                pushplus_notify("AI风向标操作失败", f"操作任务“{task}”CD调用失败。")
            return


if __name__ == "__main__":
    main()
