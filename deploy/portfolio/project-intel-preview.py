"""Publish only approved public source excerpts and aggregate paper matrices."""
import fcntl
import json
import os
import re
import tempfile
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

DATA = Path('/srv/intelligence-external/data/current')
DESTINATION = Path('/var/www/ryder-intel-preview/data.json')
SOURCES = {
    'technology': ('articles-technology-first', {
        'ithome_ai_rss': ('www.ithome.com', 'IT之家'),
        '36kr_ai_rss': ('36kr.com', '36氪'),
    }),
    'industry': ('articles-industry-first', {
        '36kr_news': ('36kr.com', '36氪'),
        'pedaily_financing': ('news.pedaily.cn', '投资界'),
        'chinaventure_financing': ('www.chinaventure.com.cn', '投中网'),
        'tmtpost_news': ('www.tmtpost.com', '钛媒体'),
    }),
    'policy': ('policy', {
        'gov_cn_zhengce': ('www.gov.cn', '中国政府网'),
        'miit_policy': ('www.miit.gov.cn', '工业和信息化部'),
        'beijing_zhengce': ('www.beijing.gov.cn', '北京市人民政府'),
        'bjkw_policy': ('kw.beijing.gov.cn', '北京市科委、中关村管委会'),
        'samr_news': ('www.samr.gov.cn', '国家市场监督管理总局'),
        'moe_policy': ('www.moe.gov.cn', '教育部'),
    }),
}
TOPICS = {
    'llm': ['大语言模型', 'Language models'],
    'reasoning': ['推理与测试时计算', 'Reasoning'],
    'agent': ['智能体', 'Agents'],
    'multimodal': ['多模态', 'Multimodal'],
    'safety': ['安全与对齐', 'Safety & alignment'],
    'diffusion': ['扩散与生成模型', 'Diffusion'],
    'rl': ['强化学习', 'Reinforcement learning'],
    'embodied': ['具身智能与机器人', 'Robotics'],
}
VENUES = ['NeurIPS', 'ICML', 'ICLR', 'CVPR', 'AAAI', 'ACL']


def read(edition, name):
    return json.loads((edition / f'{name}.json').read_text())


def compact(value, limit):
    if not isinstance(value, str):
        return ''
    value = re.sub(r'<[^>]{0,250}>|https?://[^\s）)]+', ' ', value)
    value = ' '.join(value.split())
    return value if len(value) <= limit else value[:limit - 1].rstrip() + '…'


def summaries(edition, dataset, sources):
    selected = []
    seen = set()
    for item in read(edition, dataset)['items']:
        if not isinstance(item, dict) or item.get('summary_status') != 'verified':
            continue
        source_id = item.get('source_id')
        source = sources.get(source_id) if isinstance(source_id, str) else None
        url = item.get('url') or item.get('sourceUrl')
        if not source or not isinstance(url, str) or len(url) > 1000:
            continue
        try:
            parsed = urlsplit(url)
        except ValueError:
            continue
        if parsed.scheme != 'https' or parsed.netloc != source[0] or not parsed.path.startswith('/'):
            continue
        title = compact(item.get('title'), 86)
        excerpt = compact(item.get('summary'), 154)
        date = item.get('published_at') or item.get('date')
        day = re.match(r'\d{4}-\d{2}-\d{2}', date) if isinstance(date, str) else None
        if title and title not in seen and len(excerpt) >= 20 and day:
            selected.append({'title': title, 'excerpt': excerpt, 'source': source[1], 'date': day[0]})
            seen.add(title)
        if len(selected) == 4:
            break
    return selected


def metric(value):
    if type(value) is not int or not 0 <= value <= 1000000:
        raise ValueError('Unexpected paper count')
    return value if value >= 5 else None


def project(edition):
    published = datetime.fromisoformat(read(edition, 'manifest')['generatedAt'])
    if published.tzinfo is None:
        raise ValueError('Snapshot timestamp has no timezone')
    radar = read(edition, 'radar-overview')
    years = sorted(year for year in radar['meta']['years'] if type(year) is int and 2024 <= year <= published.year)[-3:]
    rows = {row['topic_id']: row for row in radar['charts']['topic_trends'] if row.get('topic_id') in TOPICS}
    if not years or not rows:
        raise ValueError('Missing paper matrix')
    return {
        'updatedAt': published.isoformat(),
        'summaries': {category: summaries(edition, dataset, sources)
                      for category, (dataset, sources) in SOURCES.items()},
        'venues': VENUES,
        'years': years,
        'matrix': [{'label': label, 'venues': [metric(rows[key]['venue_counts'].get(col, 0)) for col in VENUES],
                    'years': [metric(rows[key]['years'].get(str(year), {}).get('count', 0)) for year in years]}
                   for key, label in TOPICS.items() if key in rows],
    }


def publish():
    with (DATA.parent / '.publish.lock').open('rb') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            return  # The timer retries after the publisher finishes.
        edition = DATA.resolve(strict=True)
        output = json.dumps(project(edition), separators=(',', ':'), ensure_ascii=False)
    if DESTINATION.exists() and DESTINATION.read_text() == output:
        return
    fd, name = tempfile.mkstemp(dir=DESTINATION.parent, prefix='.preview.')
    try:
        with os.fdopen(fd, 'w') as pending:
            pending.write(output)
            os.fchmod(pending.fileno(), 0o640)
        os.replace(name, DESTINATION)
    finally:
        Path(name).unlink(missing_ok=True)


if __name__ == '__main__':
    publish()
