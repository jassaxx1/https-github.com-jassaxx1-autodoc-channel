# MEBODYO: channel audit and 30-day plan (22 Dec 2026 – 20 Jan 2027)

## 1. Audit (real numbers, 22 Dec 2026)

| Metric | Now | Goal |
|---|---|---|
| Subscribers | 3 | 1,000 (YouTube Partner Program) |
| Total views | 2,314 | 10M Shorts views in 90 days, or 4,000 watch hours in 12 months |
| Public videos | 5 of 10 uploaded | all |

| Video | Views | Likes | Verdict |
|---|---|---|---|
| What NYE Alcohol Does to Your Body | 1,327 | 37 | Winner: timely + a substance people use tonight + a body timeline |
| Quit Sugar for 30 Days | 156 | 5 | OK |
| Don't Sleep for 11 Days (Day 1/30) | 118 | 4 | OK |
| Lost in a Snowstorm (long film) | 6 | 2 | New; title had "#shorts" on a 5-min video |
| Why 88% of Resolutions Fail | 3 | 0 | Flop: abstract self-help, 8 hashtags in the title |

**What the numbers say**
1. Timely + a concrete substance/action + "what it does to your body" wins (NYE alcohol: 10× everything else).
2. Abstract or motivational topics flop. Stay with hard body science.
3. Hashtag-stuffed titles do worse. Titles stay clean: at most "#Shorts".
4. Half the uploads were never seen because they stayed private. Until the API audit is approved,
   every upload needs one tap in YouTube Studio (Content → Visibility → Public).

**Problems found and fixed today**
- Scheduled runs made videos but never uploaded them (GitHub treats a missing input as "false").
  Fixed; Day 2 is being remade and uploaded.
- Topics that repeated the 30-day series (knuckles, brain freeze, cold shower) or an already-made video
  (honey) were removed from the Shorts calendar.

## 2. Biggest growth opportunities
1. **Holiday + New Year timing.** Christmas eating (digestion hacks 22–26 Dec), NYE drinking (29–30 Dec),
   Dry January / gym / caffeine reset (31 Dec – 10 Jan), winter (cold, low mood). Dry January is the anchor
   January trend; the "reset, not all-or-nothing" framing is growing.
2. **Body hacks with an honest verdict** ("does it really work?"): saveable, shareable, comment-driving.
3. **Short-stakes hooks**: "in 24 hours", "in 60 minutes" beat "30 days" on retention (audit finding).
4. **3D motion Shorts** (Kaggle look) once the first one is approved: closest to the viral reference format.
5. **Long story films** twice a week for watch hours (the second YPP route) and binge sessions.

## 3. Production capacity (all automatic)
- **Every morning 13:23 UTC:** 30-day series episode (Short).
- **Every evening 23:47 UTC:** calendar Short (topics.txt, in the order below).
- **Wed + Sun evening:** a ~5 min story film with chapters (long_topics.txt).
- About 2 Shorts a day + 2 films a week. More would not help reach and would hurt quality.
- **3D look:** about 2 hours of Kaggle GPU per Short (free: ~30 h/week), so at most one a day, in the
  evening slot, once approved.

## 4. Calendar

> **Changed 24 Dec (vidIQ research):** the evening Shorts from 24 Dec now follow the order in `topics.txt`,
> not the Evening column below. Everyday body questions moved to the front and single remedies to the back.

| Date | Morning: series Short | Evening: Short | Long film |
|---|---|---|---|
| Tue 22 Dec | Day 2: What Happens to Your Body When You Stop Eating (re-upload) | Why Ginger Settles an Upset Stomach in Minutes |  |
| Wed 23 Dec | Day 3: What Happens If You Hold Your Pee Too Long | Why Fennel Seeds After a Meal Help Digestion | Climbing Everest: What Happens to Your Body in the Death Zone |
| Thu 24 Dec | Day 4: What Happens If You Drink Too Much Water | Why Sleeping on Your Left Side Can Ease Heartburn |  |
| Fri 25 Dec | Day 5: What Happens If You Swallow Chewing Gum | The Ajwain Trick for Bloating: What Science Says |  |
| Sat 26 Dec | Day 6: What Happens to Your Body in Space | Why Chewing Gum Stops Your Ears Popping on a Plane |  |
| Sun 27 Dec | Day 7: What Happens When You Get Struck by Lightning | Why a Saltwater Gargle Helps a Sore Throat | Falling Through Ice: The First 10 Minutes |
| Mon 28 Dec | Day 8: What Happens If You Drink Seawater | Does Vitamin C Really Stop a Cold? |  |
| Tue 29 Dec | Day 9: What Happens If You Stop Drinking Water | What One Night of Heavy Drinking Does to Your Body in 24 Hours |  |
| Wed 30 Dec | Day 10: What Happens When You Hold Your Breath | Does Drinking Water Before Bed Really Prevent a Hangover? | The Morning After: A Hangover Story |
| Thu 31 Dec | Day 11: What Happens If You Stare at the Sun | What Happens to Your Body When You Quit Alcohol for 30 Days |  |
| Fri 01 Jan | Day 12: What Happens to Your Body When You Quit Smoking | What Happens to Your Muscles When You Start Going to the Gym |  |
| Sat 02 Jan | Day 13: What Happens If You Drink Energy Drinks Every Day | Why You Get a Headache When You Skip Coffee |  |
| Sun 03 Jan | Day 14: What Happens to Your Body After an All-Nighter | The Coffee Nap: Drink Coffee, Then Sleep 20 Minutes | 31 Days Without Alcohol: What Dry January Does Inside Your Body |
| Mon 04 Jan | Day 15: What Happens When You Crack Your Knuckles | The 20-20-20 Rule That Saves Your Eyes From Screens |  |
| Tue 05 Jan | Day 16: What Happens If You Never Brush Your Teeth | Breathe Out Longer Than You Breathe In to Calm Down Fast |  |
| Wed 06 Jan | Day 17: What Happens to Your Body When You Get Electrocuted | Why Your Body Burns More Fat in the Cold | Seven Days Without Food: Hour by Hour |
| Thu 07 Jan | Day 18: What Happens If You Sit All Day | Why Winter Makes You Sad and Sleepy |  |
| Fri 08 Jan | Day 19: What Happens When You Get a Brain Freeze | Apple Cider Vinegar Before Meals: Hack or Hype? |  |
| Sat 09 Jan | Day 20: What Happens to Your Body When You Faint | Cinnamon and Blood Sugar: Does It Really Work? |  |
| Sun 10 Jan | Day 21: What Happens During a Hangover | What Happens to Your Lungs When You Vape | Six Months in Space: What Happens to an Astronaut's Body |
| Mon 11 Jan | Day 22: What Happens When You Eat Super Spicy Food | Splash Cold Water on Your Face to Calm Panic Instantly |  |
| Tue 12 Jan | Day 23: What Happens to Your Body Under Extreme Stress | Why Wearing Socks to Bed Helps You Fall Asleep Faster |  |
| Wed 13 Jan | Day 24: What Happens If You Take a Cold Shower Every Day | Why Turmeric Works Better With Black Pepper | Running 100 Miles Nonstop: What It Does to the Human Body |
| Thu 14 Jan | Day 25: What Happens to Your Body in the Deep Ocean | What Instant Noodles Really Do to Your Body |  |
| Fri 15 Jan | Day 26: What Happens When You Get Sunburned | Can a Banana Before Bed Help You Sleep? |  |
| Sat 16 Jan | Day 27: What Happens When a Mosquito Bites You | Why Rubbing a Bump Actually Makes It Hurt Less |  |
| Sun 17 Jan | Day 28: What Happens If You Eat Too Much Salt | Do Carrots Really Improve Your Eyesight? | A Mother Lifts a Car: The Science of Hysterical Strength |
| Mon 18 Jan | Day 29: What Happens to Your Body When You Have a Fever | Why Your Muscles Remember Old Workouts |  |
| Tue 19 Jan | Day 30: What Happens When You Stop Exercising | Hold Your Breath or Drink Upside Down? The Hiccup Cures Tested |  |
| Wed 20 Jan | — | Never Pop a Pimple in the Danger Triangle of Your Face | The Night of a Panic Attack |

## 5. Rules for every video (built into the bot)
- Facts only from the cited sources; automatic fact-check; honest verdict on hacks; no doses or diagnoses.
- Hook in the first second, an open loop, no intro, loop ending (Shorts); cliffhangers + chapters (films).
- Title ≤ 60 characters, curiosity without lying, at most "#Shorts". Tags and 3 hashtags in the description.
- Sources, licences and the disclaimer in every description. AI realistic imagery is labelled.

## 6. Engagement (manual, YouTube has no API for these)
- **Pin a comment** on each new video that asks a question, e.g. "Have you tried this? Did it work for you?".
- **Community posts** (unlocked for most channels with a few subscribers; post from the YouTube app):
  - 24 Dec: Poll "Which holiday food makes you sleepiest? Turkey / Chocolate / Bread / Wine"
  - 31 Dec: "Tomorrow: what 30 days without alcohol does to your body. Doing Dry January? 🙋"
  - 7 Jan: Quiz "Which burns more fat: shivering or a 15-min walk?" (answer in the 6 Jan Short)
  - 14 Jan: "What should Dr. Bean explain next? Best comment becomes a video."
- Reply to comments: `/yt-comment` drafts replies; they are posted only after approval.

## 7. Monetization path (no paid shortcuts)
1. Reach YPP: 1,000 subscribers + either 10M Shorts views in 90 days or 4,000 long-form watch hours.
   The long films are the more reachable route at this size; Shorts bring the subscribers.
2. After YPP: ads (health is a well-paying ad category), then a free newsletter / "30 days" PDF as a
   lead magnet, then carefully chosen affiliate links (books, sleep/fitness gear) clearly disclosed.
3. Sponsorships only after ~10k subscribers, and never for supplements or anything making health claims.
   Any agreement or spending needs the owner's approval.

## 8. Weekly report (every Monday, automatic)
The "Channel tools" workflow runs `audit` every Monday: subscribers, views, best/worst videos,
private videos to fix, and what to change. `retention` adds % watched once the Analytics scope is added.
Targets for this 30 days: 100 subscribers, 25,000 views, at least one Short over 10,000 views.

## 9. Needs the owner (pending)
- [ ] Set private videos public in YouTube Studio (until the API audit is approved).
- [ ] Watch the 3D honey Short (https://youtu.be/_BKelqlgAeY) and approve or reject the 3D look.
- [ ] Remove "#shorts" from the "Lost in a Snowstorm" title (it is a 5-minute video).
- [ ] Optional: Analytics scope for real retention numbers (see /yt-retention).
