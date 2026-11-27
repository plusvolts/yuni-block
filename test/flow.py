# 윤이 블록 자동 테스트: 저장소 폴더에서 python3 -m http.server 8765 (다른 포트는 PORT=8781), test 폴더에서 python3 flow.py tab 1280 800 0 / phone 390 844 1
# 점검: 하루 흐름(인사→복습→새 블록→미션→자유 만들기→하루 끝), 공통 요구사항(별 64·암호 61·통계 62·탭 63·이전 17·저장키 16), 미션 60개 정답 예시 자동 풀이
# v1.2.0: 복습 미션 2개(둘째 날부터, 약한 블록 우선), 미션 힌트 순서(1 격려 → 2 빠진 블록 강조 → 3 흰 자리 → 4 정답·다음▶), 팔레트 개수(필요 블록 + 2~3, 최소 4)
import asyncio, sys, json, os
from playwright.async_api import async_playwright
JS100 = "(()=>{const S=YUNI.state; const g=Math.max(1,Number(S.settings.goalStars)); const snap=JSON.stringify([S.stars,S.goalBase,S.rewards]); const r0=S.rewards.length, b0=S.goalBase; window.__rwAuto=false; S.stars=b0+g*2+3; const n=YUNI.checkGoal(); let ok=n===2 && S.rewards.length===r0+2 && S.goalBase===b0+g*2 && S.stars-S.goalBase===3 && S.rewards[r0].auto===true && S.rewards[r0].stars===g && !!document.getElementById('rewardWon'); const btn=document.querySelector('[data-act=rewardok]'); if(btn) btn.click(); ok=ok && !document.getElementById('rewardWon') && !document.querySelector('[data-act=gave]'); window.__rwAuto=true; const [a,b,c]=JSON.parse(snap); S.stars=a; S.goalBase=b; S.rewards=c; return ok;})()"  # 공통 100: 목표 2번 채우면 보상 2개·남은 별 3 이월·축하 화면 → 확인으로 닫힘·보상 줬어요 버튼 없음 (검사 뒤 원래 상태로)
URL = 'http://localhost:%s/' % os.environ.get('PORT', '8765')
MOCK = r"""
window.__rwAuto = true; setInterval(() => { const d = document.getElementById('rewardWon'); if (d && window.__rwAuto) d.remove(); }, 30); // 테스트: 공통 100 축하 화면은 자동으로 닫음(JS100 검사 때만 열어 둠)
window.speechSynthesis.speak = function(u){ window.__said=(window.__said||[]); window.__said.push(u.text); setTimeout(()=>u.onend&&u.onend(), 5); };
window.speechSynthesis.cancel = function(){};
window.__KO_LOG = [];
// 공통 65: 한국어 녹음은 실제로 요청하되 빨리 끝내기 (테스트 시간 줄이기)
const _play = HTMLMediaElement.prototype.play;
HTMLMediaElement.prototype.play = function(){ const p = _play.call(this); if (/audio-ko\//.test(this.src)) { const a = this; const end = () => setTimeout(()=>{ try{ a.pause(); }catch(e){} a.dispatchEvent(new Event('ended')); }, 60); if (a.readyState >= 4) end(); else { a.addEventListener('canplaythrough', end, {once:true}); a.addEventListener('error', end, {once:true}); setTimeout(end, 800); } } return p; };
if(!localStorage.getItem("yuni-block-v1")) localStorage.setItem("yuni-block-v1", JSON.stringify({settings:{}}));
"""

async def run(name, vw, vh, mobile):
    REQ = {}
    src = open('../app.js', encoding='utf-8').read()
    REQ['공통 11 밤 잠금 없음'] = 'nightHour' not in src
    REQ['공통 16 저장 키 yuni-block-v1'] = "const KEY = 'yuni-block-v1'" in src
    REQ['공통 34 타이머 없음'] = 'setTimeout(() => { if (my === actToken && !micBusy' not in src
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        ctx = await b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=1.5 if not mobile else 2, is_mobile=mobile, has_touch=True, locale='ko-KR')
        await ctx.add_init_script(MOCK)
        pg = await ctx.new_page()
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: m.type == 'error' and errs.append(m.text))
        await pg.goto(URL); await pg.wait_for_timeout(500)
        REQ['CREQ-52 블록 35개·6색'] = await pg.evaluate("Object.keys(CONTENT.blocks).length===35 && new Set(Object.values(CONTENT.blocks).map(b=>b.cat)).size===6")
        REQ['CREQ-51 12단원×5일, 1~6단원 미션 2개/일'] = await pg.evaluate("CONTENT.units.length===12 && CONTENT.units.every(u=>u.days.length===5) && CONTENT.units.slice(0,6).every(u=>u.days.every(d=>d.m.length===2))")
        REQ['공통 06 은후 없음·현이/초록이/미소/이모/삼촌'] = await pg.evaluate("!Object.values(CONTENT.friends).some(f=>f.name.includes('은후')) && ['hyun','chorok','miso','imo','samchon'].every(k=>CONTENT.friends[k])")
        await pg.screenshot(path=f'../shots/{name}-1-home.png')
        stars = lambda: pg.evaluate("YUNI.state.stars")
        cur = lambda: pg.evaluate("JSON.stringify([YUNI.lesson.s, YUNI.lesson.i])")
        async def moved_from(k, timeout=30000):
            await pg.wait_for_function("!YUNI.lesson || JSON.stringify([YUNI.lesson.s, YUNI.lesson.i]) !== %s || document.querySelector('.reward .big-stars')" % json.dumps(k), timeout=timeout)
            await pg.wait_for_timeout(300)
        async def solve(lead_sol, chars=None):
            # 정답 예시를 블록판에 넣고 실행 (톡 캐릭터는 톡까지)
            if chars:
                for c in chars: await pg.evaluate("YUNI.lesson.setProg(%s, %s)" % (json.dumps(c['id']), json.dumps(c['sol'])))
            else: await pg.evaluate("YUNI.lesson.setProg('lead', %s)" % json.dumps(lead_sol))
            await pg.evaluate("YUNI.lesson.run('flag')")
            await pg.wait_for_function("!YUNI.stage || YUNI.stage.running===0", timeout=30000); await pg.wait_for_timeout(200)
            if chars:
                for c in chars:
                    if c.get('hat') == 'tap':
                        await pg.evaluate("YUNI.lesson.run('tap', %s)" % json.dumps(c['id']))
                        await pg.wait_for_function("!YUNI.stage || YUNI.stage.running===0", timeout=30000); await pg.wait_for_timeout(200)
        # ---- 하루 흐름 (1단원 1일차) ----
        await pg.click('[data-act=go]'); await pg.wait_for_timeout(400)
        seen = set(); T64 = {}; prev_tested = False; wrong_done = False
        for step in range(600):  # v1.2.0: 복습 2개가 늘어 하루 흐름이 길어짐
            await pg.wait_for_timeout(250)
            if await pg.evaluate("!!document.querySelector('.reward .big-stars')"):
                await pg.screenshot(path=f'../shots/{name}-9-reward.png')
                day_stars = await stars(); REQ['공통 18 하루 별 50개 이하'] = 0 < day_stars <= 50
                REQ['CREQ-58 스티커 받음'] = await pg.evaluate("Object.keys(YUNI.state.stickers).length>=1")
                REQ['CREQ-57 레벨(배운 블록) 올라감'] = await pg.evaluate("YUNI.level()>=2")
                break
            act = await pg.evaluate("(()=>{const a=YUNI.act; if(!a) return null; return {type:a.type, t:a.t, sol:a.m&&a.m.sol, chars:a.m&&a.m.chars, fix:a.fix, review:a.review}})()")
            if not act: continue
            t = act['type']
            if t not in seen: seen.add(t); await pg.wait_for_timeout(600); await pg.screenshot(path=f'../shots/{name}-2-{t}.png')
            if t == 'greet': await pg.click('[data-act=next]'); await pg.wait_for_timeout(300)
            elif t == 'msg': await pg.evaluate("YUNI.act && YUNI.act.type==='msg' && document.querySelector('[data-act=next]')?.click()")
            elif t == 'learn':
                if not prev_tested:
                    prev_tested = True
                    await pg.click('[data-act=prev]'); await pg.wait_for_timeout(300)
                    back = await pg.evaluate("JSON.stringify([YUNI.act.type, YUNI.state.pos.s])"); print(' prev from learn ->', back)
                    REQ['공통 17 이전 버튼'] = back.startswith('["greet"') or back.startswith('["msg"')
                    await pg.click('[data-act=next]'); await pg.wait_for_timeout(300); continue
                k = await cur(); s0 = await stars()
                if 'drag' not in REQ:
                    # CREQ-52 실제 끌어다 붙이기: 팔레트 블록을 코딩판으로 끌어 놓고, 다시 팔레트로 끌어 지우기
                    n0 = await pg.evaluate("YUNI.ws.get().length")
                    src = await pg.locator('[data-pal]').last.bounding_box(); dst = await pg.locator('.prog-row.main').bounding_box()
                    await pg.mouse.move(src['x'] + src['width'] / 2, src['y'] + src['height'] / 2); await pg.mouse.down()
                    for i in range(1, 11): await pg.mouse.move(src['x'] + (dst['x'] + dst['width'] - 40 - src['x']) * i / 10, src['y'] + (dst['y'] + dst['height'] / 2 - src['y']) * i / 10)
                    await pg.mouse.up(); await pg.wait_for_timeout(200)
                    n1 = await pg.evaluate("YUNI.ws.get().length"); ghosts = await pg.locator('.drag-ghost').count()
                    blk = await pg.locator('.prog-row.main [data-path]').last.bounding_box(); pal = await pg.locator('.palette').bounding_box()
                    await pg.mouse.move(blk['x'] + blk['width'] / 2, blk['y'] + blk['height'] / 2); await pg.mouse.down()
                    for i in range(1, 11): await pg.mouse.move(blk['x'] + (pal['x'] + 30 - blk['x']) * i / 10, blk['y'] + (pal['y'] + pal['height'] / 2 - blk['y']) * i / 10)
                    await pg.mouse.up(); await pg.wait_for_timeout(200)
                    n2 = await pg.evaluate("YUNI.ws.get().length"); ghosts2 = await pg.locator('.drag-ghost').count()
                    print(' drag: prog', n0, '->', n1, '-> delete', n2, ' ghosts', ghosts, ghosts2)
                    REQ['CREQ-52 끌어다 붙이기·팔레트로 끌어 삭제, 남는 유령 없음'] = n1 == n0 + 1 and n2 == n0 and ghosts == 0 and ghosts2 == 0
                    # 블록이 많아도 옆 스크롤 없이 줄바꿈, 톡 해서 고르고 ◀ ▶ 🗑로 옮기기·지우기
                    await pg.evaluate("YUNI.lesson.setProg('lead', ['flag','right:1','left:1','up:1','down:1','right:2','left:2','up:2','down:2','right:3','left:3','up:3','down:3','right:4','left:4'])"); await pg.wait_for_timeout(100)
                    nowrap = await pg.evaluate("(()=>{const w=document.querySelector('.prog-wrap'); return w.scrollWidth<=w.clientWidth+1 && w.getBoundingClientRect().height>120})()")
                    await pg.locator('.prog-row.main [data-path="2"]').click(); await pg.wait_for_timeout(100)
                    sel = await pg.evaluate("document.querySelector('.blk.selected')?.dataset.path"); tools = not await pg.evaluate("document.querySelector('.blk-tools').hidden")
                    await pg.click('[data-tool=right]'); await pg.wait_for_timeout(100); p1 = await pg.evaluate("BLOCKS.toStr(YUNI.ws.get().slice(0,4))")
                    await pg.click('[data-tool=del]'); await pg.wait_for_timeout(100); p2 = await pg.evaluate("BLOCKS.toStr(YUNI.ws.get().slice(0,3))"); nsel = await pg.locator('.blk.selected').count()
                    print(' edit: wrap', nowrap, 'sel', sel, tools, 'move->', p1, 'del->', p2)
                    REQ['CREQ-52 블록 많으면 줄바꿈(옆 스크롤 없음)'] = nowrap
                    REQ['CREQ-70 블록 톡 → 고르기, ▶로 순서 바꾸기, 🗑로 지우기'] = sel == '2' and tools and p1 == 'flag,right:1,up:1,left:1' and p2 == 'flag,right:1,up:1' and nsel == 0
                    # 1칸 블록 두 개 = 2칸 (따라 놓기 정답 인정)
                    REQ['CREQ-52 1칸 블록 두 개 = 2칸'] = await pg.evaluate("BLOCKS.same(BLOCKS.parseProg(['flag','right:1','right:1']), BLOCKS.parseProg(['flag','right:2']))")
                if not wrong_done:
                    # 공통 64: 틀린 걸 놓고 실행 → 별 0, 다시 맞게 놓으면 별 1 (빨간 X·땡 없음)
                    wrong_done = True
                    await pg.evaluate("YUNI.lesson.setProg('lead', ['flag','right:1'])"); await pg.click('[data-act=run]')
                    await pg.wait_for_function("!YUNI.stage || YUNI.stage.running===0"); await pg.wait_for_timeout(600)
                    body = await pg.inner_text('body'); s1 = await stars()
                    await pg.screenshot(path=f'../shots/{name}-3-wrong.png')
                    calm = '땡' not in body and await pg.locator('.wrong').count() == 0
                await pg.evaluate("YUNI.lesson.setProg('lead', YUNI.lesson.target)"); await pg.click('[data-act=run]')
                await moved_from(k); s2 = await stars()
                if 'learn' not in T64: T64['learn'] = calm and s1 == s0 and s2 == s0 + 1; print(' 64 learn: wrong', s0, '->', s1, ' correct', s2, calm)
            elif t == 'mission':
                k = await cur(); s0 = await stars()
                if act['fix'] and 'fix' not in T64:
                    # 고치기 미션: 주어진 틀린 프로그램 그대로 실행 → 실패(별 0) → 4번 실패 뒤(v1.2.0, 전엔 3번) 정답 보여주고 "다음 ▶" → 넘어가면 별 0, 이전으로 와서 맞혀도 별 0
                    for _ in range(3):
                        await pg.click('[data-act=run]'); await pg.wait_for_function("!YUNI.stage || YUNI.stage.running===0"); await pg.wait_for_timeout(500)
                    early = await pg.locator('[data-act=skipnext]').count()  # 3번째까지는 정답 버튼 없음
                    await pg.click('[data-act=run]'); await pg.wait_for_function("!YUNI.stage || YUNI.stage.running===0"); await pg.wait_for_timeout(500)
                    btn = await pg.locator('[data-act=skipnext]').count() if early == 0 else 0; ghost = await pg.locator('.ghost-slot').count(); s1 = await stars()
                    body = await pg.inner_text('body'); calm = '땡' not in body
                    await pg.screenshot(path=f'../shots/{name}-4-reveal.png')
                    await pg.click('[data-act=skipnext]'); await moved_from(k); s2 = await stars()
                    await pg.click('[data-act=prev]'); await pg.wait_for_timeout(400); back = await cur() == k
                    await solve(act['sol'], act['chars']); await moved_from(k); s3 = await stars()
                    T64['fix'] = btn == 1 and ghost == 1 and calm and s1 == s0 and s2 == s0 and back and s3 == s0
                    print(' 64 fix: reveal', btn, ghost, calm, ' stars', s0, s1, '-> skip', s2, '-> prev+correct', s3, back)
                    continue
                if 'hint' not in T64 and not act['fix'] and not act['chars']:
                    # v1.2.0 힌트 순서: 빈 블록판으로 4번 실행 → 1 격려만(힌트 글·강조·흰 자리 없음) → 2 빠진 블록 강조(glow) → 3 흰 자리(ghost) → 4 정답 + 다음 ▶
                    seq = []
                    for n in range(4):
                        await pg.evaluate("YUNI.lesson.setProg('lead', ['flag'])"); await pg.click('[data-act=run]'); await pg.wait_for_function("!YUNI.stage || YUNI.stage.running===0"); await pg.wait_for_timeout(500)
                        seq.append(await pg.evaluate("[document.querySelector('#hint').textContent.trim().length>0, document.querySelectorAll('.blk.pal.glow').length, document.querySelectorAll('.ghost-slot').length, document.querySelectorAll('[data-act=skipnext]').length]"))
                    print(' hint seq:', seq)
                    T64['hint'] = seq[0] == [False, 0, 0, 0] and seq[1][:2] == [True, 1] and seq[1][2:] == [0, 0] and seq[2][1:] == [0, 1, 0] and seq[3][2:] == [1, 1]
                    # 팔레트가 폰 세로에서도 넘치지 않는지 (줄바꿈)
                    REQ['CREQ-53 팔레트가 화면 폭 안에서 줄바꿈'] = await pg.evaluate("(()=>{const p=document.querySelector('.palette'); const r=p.getBoundingClientRect(); return p.scrollWidth<=p.clientWidth+1 && r.right<=innerWidth+1})()")
                    await pg.screenshot(path=f'../shots/{name}-4-hint.png')
                if 'reset' not in REQ:
                    # ↺ 처음부터: 블록판이 처음 상태(시작 블록만 또는 고치기 문제의 주어진 블록)로, 무대도 처음 자리로
                    await pg.evaluate("YUNI.lesson.setProg('lead', ['flag','right:1','left:1'])"); await pg.click('[data-act=run]'); await pg.wait_for_function("!YUNI.stage || YUNI.stage.running===0")
                    await pg.click('[data-act=reset]'); await pg.wait_for_timeout(300)
                    prog = await pg.evaluate("BLOCKS.toStr(YUNI.ws.get())"); items = await pg.evaluate("Object.keys(YUNI.stage.items).length"); pos = await pg.evaluate("(()=>{const c=YUNI.stage.chars.lead; return c.x===c.sx && c.y===c.sy})()")
                    print(' reset:', prog, 'items', items, 'home', pos)
                    REQ['↺ 처음부터: 블록판·무대 초기화'] = prog == 'flag' and items >= 1 and pos
                await solve(act['sol'], act['chars']); await moved_from(k); s1 = await stars()
                if 'mission' not in T64: T64['mission'] = s1 == s0 + 1; print(' mission solved: stars', s0, '->', s1)
            elif t == 'free':
                await pg.wait_for_timeout(500)
                await pg.click('[data-act=addchar][data-arg=hyun]'); await pg.wait_for_timeout(200)
                await pg.click('[data-act=addprop]'); await pg.wait_for_timeout(200)
                await pg.evaluate("YUNI.lesson.setProg('hyun', ['tap','right:2','say:🎉'])")
                await pg.click('[data-act=run]'); await pg.wait_for_function("!YUNI.stage || YUNI.stage.running===0"); await pg.wait_for_timeout(300)
                await pg.screenshot(path=f'../shots/{name}-5-free.png')
                s0 = await stars(); await pg.click('[data-act=done]'); await pg.wait_for_timeout(800); s1 = await stars()
                REQ['CREQ-56 자유 만들기 저장 → 내 작품·별 2'] = await pg.evaluate("YUNI.state.works.length===1") and s1 >= s0 + 2
        print(' 64', T64)
        REQ['공통 64 새 블록: 틀리면 0, 다시 맞히면 별 1, 땡 없음'] = T64.get('learn') is True
        REQ['공통 64 고치기 미션: 4번 실패 뒤 정답·다음▶, 넘어가면 0, 이전으로 맞혀도 0'] = T64.get('fix') is True
        REQ['공통 07 미션 힌트 순서: 1 격려 → 2 블록 강조 → 3 흰 자리 → 4 정답'] = T64.get('hint') is True
        REQ['CREQ-54 미션 정답이면 별 1'] = T64.get('mission') is True
        # 공통 65: 하루 흐름에서 ko()가 읽은 문장이 녹음 목록(audio-ko/index.json)에 얼마나 있는지 (문장 . ! ? 단위, app.js ko()와 같은 규칙)
        cov = await pg.evaluate("""fetch('audio-ko/index.json').then(r=>r.json()).then(idx=>{ const key=t=>String(t).replace(/\\s+/g,' ').trim();
          const sen=t=>String(t).split(/(?<=[.!?])\\s+/).map(x=>x.trim()).filter(Boolean); const all=new Set(), miss=new Set();
          for (const t of window.__KO_LOG) { const parts = idx[key(t)] ? [t] : sen(t); for (const p of parts) { all.add(key(p)); if (!idx[key(p)]) miss.add(key(p)); } }
          return {n:all.size, miss:[...miss], files:Object.keys(idx).length}; })""")
        pct = 100 * (cov['n'] - len(cov['miss'])) / max(1, cov['n'])
        print(f" 65 한국어 녹음: 읽은 문장 {cov['n']}개 중 녹음 있음 {pct:.1f}% (녹음 목록 {cov['files']}개), 빠진 문장:", cov['miss'])
        REQ['공통 65 읽은 한국어 문장 95% 이상 녹음'] = cov['n'] > 0 and pct >= 95
        # ---- v1.2.0 복습 미션 2개: 첫날은 안내만, 둘째 날은 후보 1개, 셋째 날부터 2개(서로 다른 미션), 약한 블록이 든 미션이 먼저 ----
        rv = {}
        for (u, d, weak) in [(0, 1, {}), (0, 2, {}), (0, 3, {}), (2, 1, {'left': 9})]:
            await pg.evaluate("YUNI.state.pos={u:%d,d:%d,s:1}; YUNI.state.weak=%s; YUNI.state.log={}; localStorage.setItem('yuni-block-v1', JSON.stringify(YUNI.state))" % (u, d, json.dumps(weak)))
            await pg.goto(URL); await pg.wait_for_timeout(300); await pg.click('[data-act=go]'); await pg.wait_for_timeout(300)
            rv[(u, d)] = await pg.evaluate("YUNI.lesson.acts.map(a=>({type:a.type, review:!!a.review, name:a.m&&a.m.name, sol:a.m&&a.m.sol}))")
        print(' review:', {k: [a['name'] or a['type'] for a in v] for k, v in rv.items()})
        isrv = lambda v: all(a['type'] == 'mission' and a['review'] for a in v)
        REQ['CREQ-66 복습: 첫날 안내만, 둘째 날 1개, 셋째 날부터 2개(다른 미션)'] = [a['type'] for a in rv[(0, 1)]] == ['msg'] and len(rv[(0, 2)]) == 1 and isrv(rv[(0, 2)]) and len(rv[(0, 3)]) == 2 and isrv(rv[(0, 3)]) and rv[(0, 3)][0]['name'] != rv[(0, 3)][1]['name']
        REQ['CREQ-66 복습: 약한 블록이 든 미션이 먼저'] = len(rv[(2, 1)]) == 2 and any(x.startswith('left') for x in rv[(2, 1)][0]['sol']) and rv[(2, 1)][0]['name'] != rv[(2, 1)][1]['name']
        await pg.evaluate("YUNI.state.weak={}; localStorage.setItem('yuni-block-v1', JSON.stringify(YUNI.state))")
        # ---- 미션 60개 정답 예시 자동 풀이 (진도 코드로 각 일차 미션 단계 진입) + 팔레트 개수(필요 블록 + 2~3개, 최소 4, 배운 블록 안에서) ----
        fails = []; pal_bad = []
        for u in range(6):
            for d in range(1, 6):
                await pg.evaluate("YUNI.state.pos={u:%d,d:%d,s:3}; YUNI.state.log={}; localStorage.setItem('yuni-block-v1', JSON.stringify(YUNI.state))" % (u, d))  # 하루 별 50개 제한에 안 걸리게 그날 기록 비움
                await pg.goto(URL); await pg.wait_for_timeout(300); await pg.click('[data-act=go]'); await pg.wait_for_timeout(300)
                for i in range(2):
                    act = await pg.evaluate("(()=>{const a=YUNI.act; return a && {type:a.type, sol:a.m&&a.m.sol, chars:a.m&&a.m.chars, name:a.m&&a.m.name}})()")
                    if not act or act['type'] != 'mission': fails.append(f'{u+1}-{d} #{i}: 미션 아님 {act}'); break
                    pal = await pg.evaluate("(()=>{const m=YUNI.act.m; const un=YUNI.unlockedUpTo(YUNI.lesson.u, YUNI.lesson.d).filter(t=>!BLOCKS.isHat(t)); const need=new Set(); for(const p of [m.sol,m.given].concat((m.chars||[]).flatMap(c=>[c.sol,c.given]))) if(p) for(const t of BLOCKS.typesIn(BLOCKS.parseProg(p))) if(!BLOCKS.isHat(t)) need.add(t); const pals=[...document.querySelectorAll('[data-pal]')].map(e=>e.dataset.pal); return {n:pals.length, exp:Math.min(un.length, Math.max(4, need.size+(need.size<=2?3:2))), inUn:pals.every(t=>un.includes(t)), hasNeed:[...need].every(t=>pals.includes(t))}})()")
                    if not (pal['n'] == pal['exp'] and pal['inUn'] and pal['hasNeed']): pal_bad.append(f'{u+1}-{d} {act["name"]}: {pal}')
                    k = await cur(); s0 = await stars()
                    await solve(act['sol'], act['chars'])
                    try: await moved_from(k, 8000)
                    except Exception: fails.append(f'{u+1}-{d} {act["name"]}: 정답 예시로 못 풀음 (힌트: {await pg.inner_text("#hint")})'); break
                    if await stars() != s0 + 1 and not await pg.evaluate("!!document.querySelector('.reward .big-stars')"): fails.append(f'{u+1}-{d} {act["name"]}: 별 안 오름')
        REQ['CREQ-54 미션 60개 정답 예시로 모두 풀림'] = not fails
        if fails: print(' 미션 실패:', fails)
        REQ['CREQ-53 팔레트 = 필요 블록 + 2~3개(최소 4, 배운 블록 안에서)'] = not pal_bad
        if pal_bad: print(' 팔레트:', pal_bad)
        # ---- 아빠 화면: 암호(61)·통계(62)·탭(63) ----
        await pg.goto(URL); await pg.wait_for_timeout(300)
        await pg.click('[data-act=parent]'); await pg.wait_for_timeout(200)
        await pg.fill('#ans', '9999'); await pg.click('[data-act=ok]'); await pg.wait_for_timeout(200)
        no_open = await pg.locator('.ptabs').count() == 0
        await pg.fill('#ans', '1234'); await pg.click('[data-act=ok]'); await pg.wait_for_timeout(300)
        REQ['공통 61 암호 1234로 열림, 틀리면 안 열림'] = no_open and await pg.locator('.ptabs').count() == 1
        REQ['공통 63 탭 6개, 패널 1개만 보임'] = await pg.evaluate("document.querySelectorAll('.ptab').length===6 && [...document.querySelectorAll('.ppanel')].filter(p=>!p.hidden).length===1")
        await pg.click('[data-act=ptab][data-arg=stats]'); await pg.wait_for_timeout(200)
        REQ['공통 62 통계 탭 날짜별 7줄'] = await pg.evaluate("document.querySelectorAll('.stat-row').length===7 && document.querySelector('.stat-row.today')!==null")
        REQ['공통 100 별 목표 2번 채우면 보상 2개 자동 기록·남은 별 이월·축하 화면'] = await pg.evaluate(JS100)
        await pg.screenshot(path=f'../shots/{name}-7-parent-stats.png')
        await pg.click('[data-act=ptab][data-arg=settings]'); await pg.wait_for_timeout(200)
        REQ['CREQ-59 리딩 캐릭터 고르기 6종'] = await pg.evaluate("document.querySelector('[data-set=leader]').options.length===6")
        await pg.select_option('[data-set=leader]', 'robot'); await pg.wait_for_timeout(200)
        await pg.click('[data-act=home]'); await pg.wait_for_timeout(300)
        REQ['CREQ-59 캐릭터 바꾸면 홈에 반영'] = '🤖' in await pg.inner_text('.robot')
        await pg.click('[data-act=stickers]'); await pg.wait_for_timeout(300); await pg.screenshot(path=f'../shots/{name}-8-stickers.png')
        REQ['CREQ-58 스티커북 12페이지'] = '/ 12 페이지' in await pg.inner_text('body')
        await b.close()
    print(f'=== {name} ===')
    for k, v in REQ.items(): print(('OK  ' if v else 'FAIL'), k)
    if errs: print(' page errors:', errs[:5])
    return all(REQ.values()) and not errs

if __name__ == '__main__':
    a = sys.argv[1:] or ['tab', '1280', '800', '0']
    ok = asyncio.run(run(a[0], int(a[1]), int(a[2]), a[3] == '1'))
    print('ALL OK' if ok else 'SOME FAILED'); sys.exit(0 if ok else 1)
