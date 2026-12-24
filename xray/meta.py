import json,pathlib
D="\n\nGeneral info, not medical advice.%s\n\nSources:\n%s\n3D anatomy: BodyParts3D, © The Database Center for Life Science, licensed under CC Attribution 4.0 International (adapted).\n\n%s"
M={
'12-grapes':("12 Grapes at Midnight: What Your Throat Does #Shorts","Doing the 12 grapes on New Year's Eve? Here's what your throat has to pull off every time you swallow.",
 " If someone is choking and can't breathe, call emergency services right away.",
 ["https://en.wikipedia.org/wiki/Twelve_Grapes","https://en.wikipedia.org/wiki/Swallowing","https://pressbooks.pub/unmsandbox/chapter/adult-swallow-physiology/","https://my.clevelandclinic.org/health/symptoms/choking","https://www.cbsnews.com/amp/news/choking-on-grapes-can-kill-children-doctors-report","https://www.thinkspain.com/news-spain/29964/new-year-grape-eating-choking-risk-for-small-children-specialists-warn"],
 "#newyearseve #12grapes #humanbody",["12 grapes","12 grapes at midnight","new years eve","grapes under the table","how swallowing works","throat","human body","3d anatomy","what happens inside your body","mebodyo"]),
'midnight-kiss':("What a 10-Second Kiss Does to Your Body #Shorts","Your midnight kiss, seen from the inside. The 80 million figure is the researchers' estimate for one 10-second intimate kiss.","",
 ["https://microbiomejournal.biomedcentral.com/articles/10.1186/2049-2618-2-41","https://www.eurekalert.org/news-releases/887877","https://en.wikipedia.org/wiki/Kiss"],
 "#newyearseve #kiss #humanbody",["kiss","new years kiss","midnight kiss","kissing bacteria","80 million bacteria","oral microbiome","human body","3d anatomy","science facts","mebodyo"]),
'holiday-heart':("What One Night of Drinking Does to Your Heart #Shorts","Doctors call it holiday heart: a heart rhythm problem after heavy drinking, even in young, healthy people. In a study of about 200 young adults, just over 5% had a significant rhythm problem.",
 " Chest pain, fainting or trouble breathing? Call emergency services.",
 ["https://pubmed.ncbi.nlm.nih.gov/39363568/","https://www.lmu.de/en/newsroom/news-overview/news/arrhythmic-hearts-after-excessive-alcohol-consumption-edae6c90.html","https://www.heart.org/en/news/2025/12/15/before-you-toast-know-the-risks-of-holiday-heart-syndrome","https://www.heart.org/en/health-topics/atrial-fibrillation/what-is-atrial-fibrillation-afib-or-af","https://en.wikipedia.org/wiki/Holiday_heart_syndrome"],
 "#newyearseve #heart #humanbody",["holiday heart","alcohol and heart","new years eve","binge drinking","atrial fibrillation","afib","what alcohol does to your body","human body","3d anatomy","mebodyo"])}
for k,(t,d,x,s,h,tags) in M.items():
    p=pathlib.Path('/tmp/x/ready')/k; p.mkdir(parents=True,exist_ok=True)
    (p/'short_meta.json').write_text(json.dumps(dict(kind='short',title=t,description=d+D%(x,'\n'.join(s),h),tags=tags,video=k+'.mp4',thumbnail='',srt='none.srt'),indent=1,ensure_ascii=False))
