"""믹스테린 본선 시연 영상의 컷 순서, 장면별 길이, 챕터와 FFmpeg 출력.

python finale.py --check 는 외부 파일 없이 두 편집본의 시간을 확인합니다.
--export 는 원본 컷, 녹음 및 자막이 있는 제작 폴더에서 실행합니다.
"""
from pathlib import Path
import subprocess as sp, json, sys, re
old=Path('../v18/proof')
new=Path('proof')
out=Path('exports')
original=[(old/f'{p}.mp4',n) for p,n in [('begin19',383),('request21',120),('next19',240),('guest',420),('letters',576)]]
add=lambda tag,sec:(new/(tag+'.mp4'),round(sec*24))
def probe(path):
 return json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=index,codec_name,width,height,nb_frames,start_time,duration,time_base,avg_frame_rate,r_frame_rate,sample_rate,channels,pix_fmt:chapter=start_time,end_time:chapter_tags=title','-of','json',str(path)]))
def verify(f,n,master=False):
 m=probe(f);v=m['streams'][0]
 assert int(v['nb_frames'])==n and v['width']==1920 and v['height']==1080 and v['codec_name']=='h264' and v['time_base']=='1/12288',(f,v,n)
 if master:
  a=m['streams'][1]
  assert int(a['channels'])==2 and a['codec_name']=='aac'
  assert v['avg_frame_rate']==v['r_frame_rate']=='24/1'
  assert abs(float(a['duration'])-n/24)<.002 and abs(float(v['duration'])-n/24)<.002 and not float(v['start_time']) and not float(a['start_time'])
  print(f.name,len(m['chapters']),'chapters,',v['nb_frames'],'frames,',v['duration'],'seconds,',round(f.stat().st_size/1000000,2),'MB',flush=True)
def plan(full):
 name='Mixterin-Island-Finals' if full else 'Mixterin-Island-Play'
 duration=5184/24 if full else 3027/24
 timeline=(original[:3]+[add('ShortGuest',883/24)] if full else [])+[add('IslandA',18),add('IslandRest',1509/24),add('LiveD',7),add('Petals',6),add('Tree',176/24),add('LiveB',598/24)]+([add('end',22.125)] if full else [])
 a=73.75 if full else 6
 chapters=([(0,'집사들의 편지'),(743/24,'스텔라 집사의 부탁'),(49.24,'새로운 변신약, 믹스테린')] if full else [])+[(a-6,'박사와 함께 따라 하기'),(a-3.75,'아일랜드에 있는 리블리 9종'),(a+3.375,'섬에서 열매 수확하기'),(a+18.14,'연금 공방 · 눈꽃 뿔과 리본'),(a+39.71,'스텔라와 함께 만드는 눈꽃 뿔과 리본'),(a+61.585,'수확한 도라지꽃을 등에 피우기'),(a+81.875,'한 송이씩 그려서 위치를 기록하기'),(a+87.875,'트리엔 마지막에 꼭 별을 달잖아요'),(a+87.875+176/24,'가운데 꽃 한 송이를 별로 바꾸기')]+([(duration-22.125,'스텔라의 겨울 산책')] if full else [])
 assert sum(q for _,q in timeline)==round(duration*24)
 assert all(lo<hi for (lo,_),(hi,_) in zip(chapters, chapters[1:]))
 assert chapters[-1][0]<duration
 return name, duration, timeline, chapters

def master(full):
 from scipy.io.wavfile import read
 name, duration, timeline, chapters = plan(full)
 out.mkdir(exist_ok=True)
 dest=out/(name+'.mp4')
 track=new/(name+'.txt'); metadata=new/(name+'.ffmetadata')
 n=sum(q for _,q in timeline);assert n==round(24*duration)
 for f,q in timeline:verify(f,q)
 track.write_text(''.join(f"""file '{f.resolve().as_posix()}'
duration {q/24:.9f}
""" for f,q in timeline),'utf8')
 title='믹스테린 | '+('스텔라와 크리스마스 선물 · 본선 시연' if full else '박사와 함께 따라 하기')
 meta=';FFMETADATA1\ntitle='+title+'\nartist=한재욱\n'
 for (lo,topic),(hi,_) in zip(chapters,chapters[1:]+[(duration,'')]):
  meta+=f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={round(lo*1000)}\nEND={round(hi*1000)}\ntitle={topic}\n'
 metadata.write_text(meta,'utf-8')
 wav=new/(name+'.wav')
 rate,pcm=read(wav,mmap=True)
 assert abs(len(pcm)/rate-duration)<.001
 sp.run(['ffmpeg','-v','error','-nostdin','-y','-f','concat','-safe','0','-i',str(track),'-i',str(wav),'-f','ffmetadata','-i',str(metadata),'-map','0:v','-map','1:a','-map_metadata','2','-map_chapters','2','-c:v','copy','-bsf:v','setts=pts=round(PTS/512)*512:dts=round(DTS/512)*512:duration=512','-video_track_timescale','12288','-c:a','aac','-b:a','224k','-ar','44100','-movflags','+faststart','-t',str(duration),str(dest)],check=True)
 verify(dest,n,True)
 def stamp(expr):
  h,m,s,ms=map(int,re.split(r'[:,]',expr));return h*3600+m*60+s+ms/1000
 blocks=(new/(name+'.srt')).read_text('utf-8-sig').strip().split('\n\n');prev=0
 for i,c in enumerate(blocks,1):
  index,tc,txt=c.split('\n')
  lo,hi=map(stamp,tc.split(' --> '))
  assert int(index)==i and txt and prev<=lo<hi<=duration
  assert not any(k in txt for k in ['꽃 세 송이를','리본도,','전체를 눌러','우리 아이답지','재미있지','꽃밭에 별이 떴어요','아직 고르기'])
  prev=hi
 print('subtitles:',len(blocks), 'verified',flush=True)
 sp.run(['ffmpeg','-v','error','-nostdin','-xerror','-threads','4','-i',str(dest),'-map','0:v:0','-map','0:a:0','-f','null','-'],check=True)
 print(name,'decode PASS',flush=True)
if __name__=='__main__':
 if sys.argv[1:]==['--check']:
  for full in (True, False):
   name, duration, timeline, chapters=plan(full)
   print(name, len(timeline), 'clips', round(duration*24), 'frames', len(chapters), 'chapters')
 elif sys.argv[1:]==['--export']:
  master(False);master(True)
 else:
  print('python finale.py --check | --export')
