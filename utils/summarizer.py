import os
import requests

try:
    from dotenv import load_dotenv
    # 加载环境变量
    load_dotenv()
except ModuleNotFoundError:
    # 如果没有安装python-dotenv，直接从环境变量读取，不报错
    pass

ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY")
ZHIPU_API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"

def generate_news_summary(news_text: str) -> str:
    """
    调用智谱API生成新闻摘要，并用{}标注就业创业赚钱相关内容
    :param news_text: 输入新闻文本
    :return: 200-300字的摘要，相关内容用{}标注
    """
    if not ZHIPU_API_KEY:
        raise ValueError("未配置ZHIPU_API_KEY环境变量，请检查.env文件")

    system_prompt = """你是一个专业的新闻摘要生成助手，请完成以下任务：
1. 根据输入的新闻生成200-300字的简洁摘要
2. 识别摘要中与就业、创业、赚钱相关的所有句子，用{}把整个句子标注出来
3. 保持语句通顺，符合字数要求，不要添加其他额外内容"""

    user_prompt = f"""请处理以下新闻：
{news_text}"""

    headers = {
        "Authorization": f"Bearer {ZHIPU_API_KEY}",
        "Content-Type": "application/json"
    }

    data = {
        "model": "glm-4-flash",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.7,
        "max_tokens": 500
    }

    try:
        response = requests.post(ZHIPU_API_URL, headers=headers, json=data)
        response.raise_for_status()
        result = response.json()
        summary = result["choices"][0]["message"]["content"].strip()
        return summary
    except Exception as e:
        raise RuntimeError(f"调用智谱API生成摘要失败: {str(e)}")

if __name__ == "__main__":
    # 测试示例
    test_news = """近日，教育部联合多部门印发《关于促进高校毕业生创业就业的意见》，提出一系列支持举措。
    意见指出，将对符合条件的创业毕业生提供最高20万元的创业担保贷款，给予一次性创业补贴。也鼓励各地企业开发更多适合高校毕业生的就业岗位，对吸纳毕业生就业的企业给予社保补贴。
    同时，举办全国性大学生创业大赛，设立总额1亿元的奖金池支持优秀创业项目落地。不少高校已经开始组织专场招聘会，预计今年将提供超过100万个就业岗位。
    专家表示，这些政策将有效缓解当前高校毕业生就业压力，激发青年创业创新活力。"""
    try:
        summary = generate_news_summary(test_news)
        print("生成的摘要：")
        print(summary)
        print(f"字数统计：{len(summary)}")
    except Exception as e:
        print(e)
