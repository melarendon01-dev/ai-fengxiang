import requests
from bs4 import BeautifulSoup
import time
import csv
import os
from urllib.parse import urljoin

# 配置
BASE_URL = "https://www.miit.gov.cn/"
SEARCH_URL = "https://www.miit.gov.cn/search/searchResult.html"
KEYWORD = "人工智能"
OUTPUT_FILE = "miit_ai_news.csv"

# 请求头，模拟浏览器
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive"
}

def get_search_results(page=1):
    """获取搜索结果页内容"""
    params = {
        "searchKeywords": KEYWORD,
        "pageIndex": page
    }
    try:
        response = requests.get(SEARCH_URL, params=params, headers=HEADERS, timeout=10)
        response.encoding = "utf-8"
        if response.status_code == 200:
            return response.text
        else:
            print(f"请求第{page}页失败，状态码: {response.status_code}")
            return None
    except Exception as e:
        print(f"请求异常: {e}")
        return None

def parse_news_list(html):
    """解析搜索结果列表，提取新闻标题、链接、日期"""
    soup = BeautifulSoup(html, "html.parser")
    news_list = []
    # 根据工信部搜索结果页面结构调整选择器
    items = soup.select("div.search-result-list ul li")
    for item in items:
        title_tag = item.find("a")
        if not title_tag:
            continue
        title = title_tag.get_text(strip=True)
        link = title_tag.get("href")
        # 补全相对链接
        if link and not link.startswith("http"):
            link = urljoin(BASE_URL, link)
        date_tag = item.find("span")
        date = date_tag.get_text(strip=True) if date_tag else ""
        news_list.append({
            "title": title,
            "url": link,
            "publish_date": date
        })
    return news_list

def get_news_content(url):
    """抓取新闻正文内容"""
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        response.encoding = "utf-8"
        if response.status_code != 200:
            return ""
        soup = BeautifulSoup(response.text, "html.parser")
        # 工信部正文内容容器选择器
        content_tag = soup.select_one("div.article-content, div.content-body")
        if content_tag:
            # 提取所有段落文本
            paragraphs = content_tag.find_all("p")
            content = "\n".join([p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)])
            return content
        return ""
    except Exception as e:
        print(f"抓取正文失败 {url}: {e}")
        return ""

def save_to_csv(news_list, output_path):
    """保存新闻数据到CSV文件"""
    fieldnames = ["title", "publish_date", "url", "content"]
    file_exists = os.path.isfile(output_path)
    with open(output_path, "a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        for news in news_list:
            writer.writerow(news)

def main(max_pages=5):
    """主抓取函数"""
    print(f"开始从工信部抓取 {KEYWORD} 相关新闻，最多抓取 {max_pages} 页...")
    # 创建输出目录
    os.makedirs(os.path.dirname(OUTPUT_FILE) if os.path.dirname(OUTPUT_FILE) else ".", exist_ok=True)
    
    for page in range(1, max_pages + 1):
        print(f"正在处理第 {page} 页...")
        html = get_search_results(page)
        if not html:
            continue
        news_list = parse_news_list(html)
        if not news_list:
            print(f"第 {page} 页没有找到新闻，结束抓取")
            break
        # 抓取每条新闻的正文
        for news in news_list:
            print(f"正在抓取: {news['title']}")
            content = get_news_content(news['url'])
            news['content'] = content
            # 延时避免请求过快
            time.sleep(1)
        # 保存到CSV
        save_to_csv(news_list, OUTPUT_FILE)
        print(f"第 {page} 页处理完成，已保存")
        time.sleep(2)
    
    print(f"抓取完成，所有数据已保存到 {OUTPUT_FILE}")

if __name__ == "__main__":
    # 可以修改max_pages参数控制抓取页数
    main(max_pages=3)
