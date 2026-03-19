import requests
from bs4 import BeautifulSoup
import time
import os
import csv

# 创建保存目录
os.makedirs('data', exist_ok=True)

# 发改委搜索人工智能新闻的URL
BASE_URL = "http://www.ndrc.gov.cn/was5/web/search?page={page}&channelid=243508&searchword=人工智能&keyword=人工智能&orderby=&sortorder=&language=&_case=&_andname=&_tableformat=&col=&siteName=&channelid243508=undefined"

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
    'Connection': 'keep-alive'
}


def fetch_ai_news(page_start=1, page_end=5):
    """抓取发改委网站人工智能相关新闻"""
    news_list = []
    
    for page in range(page_start, page_end + 1):
        print(f"正在抓取第 {page} 页...")
        url = BASE_URL.format(page=page)
        
        try:
            response = requests.get(url, headers=headers, timeout=10)
            response.encoding = 'utf-8'
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 查找搜索结果列表
            items = soup.select('.whxres ul li')
            
            for item in items:
                a_tag = item.find('a')
                if not a_tag:
                    continue
                
                title = a_tag.get_text(strip=True)
                link = a_tag.get('href')
                # 处理相对链接
                if link and not link.startswith('http'):
                    link = 'http://www.ndrc.gov.cn' + link.lstrip('.')
                
                date_tag = item.find('span')
                date = date_tag.get_text(strip=True) if date_tag else ''
                
                # 获取新闻详情
                content = get_detail_content(link)
                
                news_list.append({
                    'title': title,
                    'date': date,
                    'url': link,
                    'content': content
                })
                
                time.sleep(0.5)
                
        except Exception as e:
            print(f"抓取第 {page} 页出错: {e}")
            continue
            
        time.sleep(1)
    
    return news_list


def get_detail_content(url):
    """获取新闻详情内容"""
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.encoding = 'utf-8'
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # 常见内容容器选择器
        content_selectors = [
            '.TRS_Editor',
            '.contentarticle',
            '.article-content',
            '#art_content',
            '.main-text'
        ]
        
        for selector in content_selectors:
            content_div = soup.select_one(selector)
            if content_div:
                # 去除多余标签，提取文本
                for tag in content_div.select('script, style, div, p[class]'):
                    tag.decompose()
                return '\n'.join([p.get_text(strip=True) for p in content_div.find_all('p') if p.get_text(strip=True)])
        
        # 如果找不到特定容器，提取body中主要文本
        body = soup.find('body')
        if body:
            return body.get_text(strip=True)[:1000] + '...' if len(body.get_text(strip=True)) > 1000 else body.get_text(strip=True)
        
        return ''
        
    except Exception as e:
        print(f"获取详情 {url} 出错: {e}")
        return ''


def save_to_csv(news_list, filename='data/ndrc_ai_news.csv'):
    """保存新闻到CSV文件"""
    with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=['title', 'date', 'url', 'content'])
        writer.writeheader()
        writer.writerows(news_list)
    print(f"新闻已保存到 {filename}")


if __name__ == '__main__':
    print("开始抓取发改委人工智能相关新闻...")
    news = fetch_ai_news(page_start=1, page_end=3)
    save_to_csv(news)
    print(f"抓取完成，共抓取 {len(news)} 条新闻")
