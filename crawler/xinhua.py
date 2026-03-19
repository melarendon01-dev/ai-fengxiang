import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import os

# 创建保存目录
if not os.path.exists('data'):
    os.makedirs('data')

# 新华社搜索人工智能相关新闻URL
BASE_URL = "http://so.news.cn/getNews"
SEARCH_KEYWORD = "人工智能"

def fetch_xinhua_ai_news(keyword, pages=3):
    """
    抓取新华社人工智能相关新闻
    """
    news_list = []
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Referer': 'http://so.news.cn/'
    }
    
    for page in range(1, pages + 1):
        print(f"正在抓取第 {page} 页新闻...")
        
        params = {
            'keyword': keyword,
            'sortField': 0,
            'page': page
        }
        
        try:
            response = requests.get(BASE_URL, params=params, headers=headers)
            response.encoding = 'utf-8'
            
            if response.status_code != 200:
                print(f"请求失败，状态码：{response.status_code}")
                continue
                
            data = response.json()
            results = data.get('results', [])
            
            for item in results:
                news = {
                    'title': item.get('title', '').replace('<em>', '').replace('</em>', ''),
                    'preview': item.get('des', '').replace('<em>', '').replace('</em>', ''),
                    'source': item.get('website', '新华网'),
                    'publish_time': item.get('pubtime', ''),
                    'url': item.get('url', '')
                }
                news_list.append(news)
                
            # 避免请求过快
            time.sleep(1)
            
        except Exception as e:
            print(f"抓取第 {page} 页出错：{str(e)}")
            continue
    
    return news_list

def get_news_detail(url):
    """
    获取新闻正文内容
    """
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    try:
        response = requests.get(url, headers=headers)
        response.encoding = 'utf-8'
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # 新华网正文通常在以下标签中
        content = ''
        article = soup.find('div', class_='article') or soup.find('div', id='content') or soup.find('div', class_='content')
        if article:
            paragraphs = article.find_all('p')
            content = '\n'.join([p.get_text().strip() for p in paragraphs if p.get_text().strip()])
            
        return content
    except Exception as e:
        print(f"获取正文出错 {url}：{str(e)}")
        return ''

def save_to_csv(news_list, filename='data/xinhua_ai_news.csv'):
    """
    保存新闻数据到CSV
    """
    df = pd.DataFrame(news_list)
    df.to_csv(filename, index=False, encoding='utf-8-sig')
    print(f"数据已保存到 {filename}")
    print(f"共抓取到 {len(news_list)} 条人工智能相关新闻")

if __name__ == '__main__':
    print("开始抓取新华社人工智能新闻...")
    news = fetch_xinhua_ai_news(SEARCH_KEYWORD, pages=5)
    save_to_csv(news)
    
    # 如果需要获取正文，可以取消下面注释
    # print("开始抓取新闻正文...")
    # for item in news:
    #     item['content'] = get_news_detail(item['url'])
    #     time.sleep(0.5)
    # save_to_csv(news, 'data/xinhua_ai_news_with_content.csv')
