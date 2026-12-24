# (spoken, caption or None (* = yellow), pause after)
def fx_grapes(h):
    p,S,T=h['put'],h['S'],h['T']
    p(0.02,h['bell'](),.42)
    for k in range(3): p(S[1]+.25+k*1.05,h['bell'](),.26)
    p(S[2]+.3,h['pop'](),.25); p(S[2]+1.9,h['pop'](),.25)
    p(S[3]+1.3,h['gulp'](),.6); p(S[4]+.5,h['gulp'](),.5); p(S[5]+.5,h['gulp'](),.6)
    for k in range(6): p(S[6]+.2+k*.42,h['gulp'](),.4)
    p(S[7]+1.7,h['boom'](),.8); p(S[-1],h['bell'](),.35)
def rhythm(h):
    """beat times shared with the picture: (time, strength)"""
    S=h['S'];T=h['T'];import random;r=random.Random(5);t=.1;out=[]
    while t<T-.1:
        i=max(k for k in range(len(S)) if S[k]<=t+1e-6); out.append(round(t,3))
        f=(t-S[i])/(( S[i+1] if i+1<len(S) else T)-S[i])
        t+= {0:r.choice([.34,.5,.78,.42,.9]),1:.8,2:.86,3:.8-.27*f,4:.58,5:.62 if f<.45 else r.choice([.36,.52,.8,.4]),6:r.choice([.36,.5,.74,.42,.6]),7:r.choice([.4,.52,.7]),8:.84,9:.7,10:.8}.get(i,.8)
    return out
def fx_heart(h):
    import json
    b=rhythm(h); json.dump(b,open('/tmp/x/beats.json','w'))
    for t in b: h['beat'](t,.62)
def fx_kiss(h):
    p,S=h['put'],h['S']
    p(.05,h['pop'](),.5)
    for k in range(9): p(.9+k*.13,h['pop'](),.10+.02*k)
    p(S[2]+1.2,h['gulp'](),.5); p(S[3]+.9,h['pop'](),.5); p(S[5]+.8,h['pop'](),.3); p(S[6]+1.5,h['pop'](),.4); p(S[8],h['boom'](),.5)
EPS={
'grapes':dict(sfx=fx_grapes,lines=[
 ("Eating twelve grapes at midnight? Watch what your throat has to do.","Eating *12 *GRAPES at midnight? Watch what your *THROAT has to do.",.08),
 ("It's a New Year's tradition from Spain. One grape for every strike of the clock.","It's a New Year's tradition from *Spain. *ONE grape for every strike of the clock.",.06),
 ("But look. You have two pipes in there. The front one goes to your lungs. The back one goes to your stomach.","But look. You have *TWO *PIPES in there. The front one goes to your *LUNGS. The back one goes to your *STOMACH.",.06),
 ("So every time you swallow, your body has to slam the airway shut.","So every time you *SWALLOW, your body has to slam the airway *SHUT.",.05),
 ("Your voice box jumps up. This little flap folds over. And you stop breathing for about half a second.","Your voice box jumps *UP. This little flap folds *OVER. And you *STOP *BREATHING for about half a second.",.08),
 ("Then the grape drops into the back pipe. It takes around ten seconds to reach your stomach.","Then the grape drops into the back pipe. It takes around *10 *SECONDS to reach your stomach.",.05),
 ("So if you race, there's a whole line of grapes still on the way down.","So if you *RACE, there's a whole *LINE of grapes still on the way down.",.05),
 ("Now laugh with one in your mouth, and it can drop into the wrong pipe.","Now *LAUGH with one in your mouth, and it can drop into the *WRONG *PIPE.",.12),
 ("In little kids, a whole grape can seal the airway. Doctors in Spain say: none for under fives.","In little kids, a whole grape can *SEAL the airway. Doctors in Spain say: *NONE for under *FIVES.",.1),
 ("So slow down. Chew every one. And send this to whoever's doing it with you.","So slow down. *CHEW every one. And *SEND *THIS to whoever's doing it with you.",.1),
]),
'heart':dict(sfx=fx_heart,pulse=0,lines=[
 ("One big night of drinking can knock your heart out of rhythm. Even if you're young and healthy.","One *BIG *NIGHT of drinking can knock your heart *OUT of rhythm. Even if you're *YOUNG and healthy.",.08),
 ("Doctors even have a name for it. Holiday heart.","Doctors even have a name for it. *HOLIDAY *HEART.",.14),
 ("This is a normal night. One spark, one beat. Steady.","This is a *NORMAL night. One spark, one beat. *STEADY.",.12),
 ("Now add drinks. In a study of young partygoers, heart rates climbed past a hundred beats a minute.","Now add *DRINKS. In a study of young partygoers, heart rates climbed past *100 beats a minute.",.08),
 ("But here's the strange part. The real trouble came later.","But here's the *STRANGE part. The real trouble came *LATER.",.12),
 ("The serious rhythm problems showed up mostly after the drinking stopped, while their bodies were recovering.","The serious rhythm problems showed up mostly *AFTER the drinking stopped, while their bodies were *RECOVERING.",.08),
 ("In one kind, the top of your heart stops squeezing properly. It just quivers.","In one kind, the *TOP of your heart stops squeezing properly. It just *QUIVERS.",.12),
 ("Blood can pool in there and clot. And if a clot reaches your brain, that's a stroke.","Blood can *POOL in there and *CLOT. And if a clot reaches your brain, that's a *STROKE.",.1),
 ("For most people, holiday heart settles within a day.","For most people, holiday heart settles within a *DAY.",.08),
 ("But chest pain, fainting, or trouble breathing? Don't sleep it off. Get emergency help.","But *CHEST *PAIN, *FAINTING, or trouble breathing? *DON'T sleep it off. Get *EMERGENCY help.",.1),
 ("Send this to your New Year's crew. Because...","Send this to your *NEW *YEAR'S crew. Because...",.04),
]),
'kiss':dict(sfx=fx_kiss,lines=[
 ("One ten second kiss can move eighty million bacteria from their mouth to yours.","One *10 second kiss can move *80 *MILLION bacteria from their mouth to *YOURS.",.1),
 ("And it gets weirder if you keep kissing.","And it gets *WEIRDER if you keep kissing.",.08),
 ("How do we know? Scientists gave one partner a yogurt drink, full of bacteria they could track.","How do we know? Scientists gave one partner a *YOGURT drink, full of bacteria they could *TRACK.",.06),
 ("Ten seconds of kissing later, they worked out how many had crossed over.","*10 *SECONDS of kissing later, they worked out how many had *CROSSED *OVER.",.08),
 ("Sounds gross. But your mouth is already home to more than seven hundred kinds.","Sounds *GROSS. But your mouth is already home to more than *700 kinds.",.06),
 ("And one kiss barely changes the mix.","And *ONE kiss barely changes the mix.",.1),
 ("But couples who kissed about nine times a day? Their spit started to match.","But couples who kissed about *9 *TIMES a day? Their spit started to *MATCH.",.12),
 ("Even their tongues had more in common than two strangers' tongues do.","Even their *TONGUES had more in common than two *STRANGERS' tongues do.",.1),
 ("One catch. Kissing can pass on cold sores and mono too. So if you're sick, save it for next year.","One *CATCH. Kissing can pass on *COLD *SORES and *MONO too. So if you're sick, *SAVE it for next year.",.1),
 ("Now send this to your midnight kiss. Because...","Now *SEND this to your *MIDNIGHT *KISS. Because...",.04),
])}
