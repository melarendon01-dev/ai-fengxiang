import requests
from bs4 import BeautifulSoup
import pandas as pd
import os
import time

# 创建保存目录
os.makedirs('data', exist_ok=True)

# 科技部人工智能相关新闻搜索URL
BASE_URL = "http://www.most.gov.cn"
SEARCH_URL = "http://www.most.gov.cn/searchresult.jsp?searchword=人工智能&searcharea=title&page={page}"

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
    "Accept-Encoding": "gzip, deflate"
}

def fetch_ai_news(page):
    """抓取指定页面的人工智能新闻"""
    url = SEARCH_URL.format(page=page)
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.encoding = 'utf-8'
        if response.status_code != 200:
            print(f"页面 {page} 请求失败，状态码: {response.status_code}")
            return []
        
        soup = BeautifulSoup(response.text, 'html.parser')
        news_list = soup.find_all('li', class_='clearfix')
        
        news_data = []
        for news in news_list:
            title_tag = news.find('a')
            if not title_tag:
                continue
            
            title = title_tag.get_text(strip=True)
            link = title_tag.get('href')
            # 处理相对链接
            if not link.startswith('http'):
                link = BASE_URL + '/' + link.lstrip('/')
            
            date_tag = news.find('span')
            date = date_tag.get_text(strip=True) if date_tag else ''
            
            news_data.append({
                'title': title,
                'date': date,
                'url': link
            })
        
        print(f"页面 {page} 抓取到 {len(news_data)} 条新闻")
        return news_data
    except Exception as e:
        print(f"抓取页面 {page} 出错: {str(e)}")
        return []

def save_to_csv(data, filename='data/most_ai_news.csv'):
    """保存数据到CSV文件"""
    df = pd.DataFrame(data)
    # 如果文件存在则追加，不存在则创建
    if os.path.exists(filename):
        df.to_csv(filename, mode='a', header=False, index=False, encoding='utf-8-sig')
    else:
        df.to_csv(filename, mode='w', header=True, index=False, encoding='utf-8-sig')
    print(f"数据已保存到 {filename}")

def main(max_pages=10):
    """主函数"""
    all_news = []
    for page in range(1, max_pages + 1):
        news = fetch_ai_news(page)
        all_news.extend(news)
        # 避免请求过快，暂停1秒
        time.sleep(1)
    
    if all_news:
        save_to_csv(all_news)
        print(f"总共抓取了 {len(all_news)} 条人工智能相关新闻")
    else:
        print("未抓取到任何新闻数据")

if __name__ == "__main__":
    # 可以修改max_pages来控制抓取页数
    main(max_pages=10)