"""철도 데이터 포털의 '전체 도시철도역사정보'(다운로드 단추와 같은 주소)를 work/에 받는다."""
import urllib.request
from pathlib import Path

SITE = 'https://data.kric.go.kr/rips'
if __name__ == '__main__':
    work = Path(__file__).parent / 'work'
    work.mkdir(exist_ok=True)
    r = urllib.request.Request(f'{SITE}/dataset/download.file?type=filedata&id=32&operation=1',
                               headers={'User-Agent': 'Mozilla/5.0', 'Referer': f'{SITE}/M_01_01/detail.do?id=32'})
    (work / 'stations.xlsx').write_bytes(urllib.request.urlopen(r, timeout=60).read())
