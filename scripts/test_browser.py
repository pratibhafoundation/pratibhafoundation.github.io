"""Browser smoke tests against the actual generated website.
External images are deliberately blocked for deterministic CI; they are tested separately before cutover.
Screenshots are review artifacts, not pixel-baseline comparisons.
"""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from urllib.parse import urlsplit
import json, os
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]; DIST=ROOT/'dist'
worker=os.environ.get('BROWSER_TEST_WORKER','all')
assert worker in ('all','layout-a','layout-b','interactions'),worker
OUT=ROOT/'test-results'
if worker!='all': OUT=OUT/worker
OUT.mkdir(parents=True,exist_ok=True)
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(DIST)))
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}/'
pages=json.loads((DIST/'search-index.json').read_text())
profile=os.environ.get('TEST_PROFILE','full')
assert profile in ('full','fast')
settings=json.loads((ROOT/'content/settings.json').read_text())
themes=('roots','hope','editorial','master') if profile=='full' else (settings.get('theme','editorial'),)
# Disjoint layout shards; the interaction worker has no layout cases.
if worker=='layout-a' and profile=='full': themes=themes[::2]
elif worker=='layout-b': 
    assert profile=='full'
    themes=themes[1::2]
elif worker=='interactions': themes=()
viewports=[(360,800),(768,1024),(1440,1000)] if profile=='full' else [(360,800),(1440,1000)]
print(f'TEST_PROFILE={profile}; worker={worker}; {len(themes)*len(viewports)*len(pages)} page-layout combinations',flush=True)
# Screenshots are visual review evidence, not pixel-baseline assertions.
# One full-page image per navigation, with lightweight aliases in a manifest.
# Keep full resolution and use JPEG for photo-heavy pages; failures remain PNG.
review_captures={}
review_aliases={}
def screenshot(page,name):
    if profile!='full': return
    viewport=page.viewport_size
    key=(page.url,viewport['width'],viewport['height'])
    target=Path(name).with_suffix('.jpg').name
    if key not in review_captures:
        page.screenshot(path=str(OUT/target),full_page=True,animations='disabled',type='jpeg',quality=85)
        review_captures[key]=target
    review_aliases[name]=review_captures[key]
def intercept(route):
    if urlsplit(route.request.url).hostname=='127.0.0.1': route.continue_()
    else: route.abort()
def setup(browser,w,h,motion='no-preference'):
    context=browser.new_context(viewport={'width':w,'height':h},reduced_motion=motion)
    context.route('**/*',intercept)
    # Standard navigation runs represent a visitor who has already dismissed
    # any real CMS promotion. Explicit fixture tests below still exercise
    # the modal as a first-time visitor. Never disable the production popup.
    import re, hashlib
    real_events=json.loads((ROOT/'content/events.json').read_text()).get('events') or []
    keys=[]
    for item in real_events:
        if item.get('popup') is not True: continue
        ident=str(item.get('event_id') or '').strip().lower()
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,79}',ident):
            ident=str(item.get('date') or '')+'-'+hashlib.sha256(str(item.get('title') or '').encode()).hexdigest()[:10]
        keys.append('pratibha-event-popup-'+ident)
    context.add_init_script("try { for (const key of "+json.dumps(keys)+") sessionStorage.setItem(key,'1'); } catch {}")
    page=context.new_page()
    errors=[]
    page.on('pageerror',lambda error: errors.append(str(error)))
    return context,page,errors
def no_overflow(page,label):
    widths=page.evaluate('''() => ({actual:document.documentElement.scrollWidth, expected:window.innerWidth})''')
    assert widths['actual']<=widths['expected']+1,(label,widths)
# Audit rendered word positions, rather than estimating from character count.
# Report remaining single-word last lines; some narrow cards/long words may
# need a natural wrap. The desktop footer is a strict one-line requirement.
wrap_audit=[]
def heading_lines(page):
    return page.locator('main h1:visible, main h2:visible, main h3:visible, .footer-action h2:visible').evaluate_all("""els=>els.flatMap(el=>{
        if(getComputedStyle(el).visibility!=='visible')return [];
        const walker=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);
        const rows=[];let node;
        while(node=walker.nextNode()){
            for(const match of node.textContent.matchAll(/\\S+/g)){
                const r=document.createRange();r.setStart(node,match.index);r.setEnd(node,match.index+match[0].length);
                const rects=Array.from(r.getClientRects()).filter(b=>b.width>0&&b.height>0);
                if(!rects.length)continue;
                const rect=rects[rects.length-1];
                let row=rows.find(x=>Math.abs(x.top-rect.top)<3);
                if(!row){row={top:rect.top,words:[]};rows.push(row)}
                row.words.push(match[0]);
            }
        }
        rows.sort((a,b)=>a.top-b.top);
        return [{text:el.textContent.trim(),lines:rows.map(r=>r.words),footer:el.matches('.footer-action h2'),wrap:getComputedStyle(el).textWrapStyle,font:parseFloat(getComputedStyle(el).fontSize)}];
    })""")
def active(page): return page.locator('.hero-slide.is-active').get_attribute('data-slide')
try:
    with sync_playwright() as p:
        browser=p.chromium.launch()
        # Test every generated page at three viewport widths under every theme.
        for theme in themes:
            for w,h in viewports:
                ctx,page,errors=setup(browser,w,h,'reduce')
                for entry in pages:
                    path=entry['path']
                    response=page.goto(base+(path+'/' if path else '')+'?theme='+theme,wait_until='load')
                    assert response and response.ok,(theme,w,path)
                    expect(page.locator('body')).to_have_attribute('data-theme',theme)
                    expect(page.locator('main h1')).to_have_count(1)
                    donation=page.locator('header .header-donate')
                    expect(donation).to_have_count(1)
                    expect(donation).to_be_visible()
                    expect(donation).to_have_text('Donate now')
                    payment=settings.get('donation_url')
                    expect(donation).to_have_attribute('href',payment or ('../donate/' if path else './donate/'))
                    dbox=donation.bounding_box()
                    brand=page.locator('header .brand').bounding_box()
                    assert dbox and brand and dbox['height']>=44 and dbox['x']>=brand['x']+brand['width']-1,(theme,w,path,dbox,brand)
                    assert dbox['x']+dbox['width']<=w-19,(theme,w,path,dbox)
                    expect(page.locator('.footer-action').get_by_role('link',name='Become a volunteer')).to_have_count(1)
                    assert page.locator('#navigation > a').all_text_contents()==['Home','About us','Our work','Gallery','Events','Contact']
                    if settings.get('social_links'):
                        expect(page.locator('.social-header .social-icon')).to_have_count(len(settings['social_links']))
                        expect(page.locator('.social-footer .social-icon')).to_have_count(len(settings['social_links']))

                    no_overflow(page,(theme,w,path))
                    # Inspect real headings at every page/theme/viewport.
                    typography=heading_lines(page)
                    footer=next(x for x in typography if x['footer'])
                    assert footer['font']>=16,(theme,w,path,footer)
                    if w>=1100:
                        assert len(footer['lines'])==1,(theme,w,path,footer)
                    else:
                        assert footer['wrap']=='balance',(theme,w,path,footer)
                        if len(footer['lines'])>1:
                            assert len(footer['lines'][-1])>=2,(theme,w,path,footer)
                    footer_box=page.locator('.footer-action h2').bounding_box()
                    action_box=page.locator('.footer-action .actions').bounding_box()
                    assert footer_box and action_box
                    if w>=1100:
                        assert footer_box['x']+footer_box['width']<=action_box['x']+1,(theme,w,path,footer_box,action_box)
                        assert page.locator('.footer-action h2').evaluate('(el)=>el.scrollWidth<=el.clientWidth+1'),(theme,w,path)
                    else:
                        assert footer_box['y']+footer_box['height']<=action_box['y']+1,(theme,w,path,footer_box,action_box)
                    for item in typography:
                        if not item['footer']:
                            assert item['wrap']=='balance',(theme,w,path,item)
                        if len(item['lines'])>1 and len(item['lines'][-1])==1:
                            wrap_audit.append(dict(theme=theme,width=w,page=path or 'home',**item))
                    if path=='donate' and theme in ('editorial','master'):
                        if profile=='full': page.locator('.footer-action').screenshot(path=str(OUT/f'footer-{theme}-{w}.png'))

                    # Compact layout budget for every generated page, across all themes.
                    sections=page.locator('main .section:visible').evaluate_all("""els=>els.map(el=>{const s=getComputedStyle(el);return [el.className,parseFloat(s.paddingTop),parseFloat(s.paddingBottom)]})""")
                    for name,top,bottom in sections:
                        assert 0<=top<=44.1 and 0<=bottom<=44.1,(theme,w,path,name,top,bottom)
                    if path:
                        head_padding=page.locator('.page-head').evaluate("(el)=>parseFloat(getComputedStyle(el).paddingTop)")
                        assert head_padding<=34.1,(theme,w,path,head_padding)
                    # Every ordinary section title should share the left reading
                    # edge of its primary content block (including narrow forms).
                    aligned=page.locator('main .section > .wrap').evaluate_all("""els=>els.flatMap(wrap=>{const head=wrap.querySelector(':scope > .section-head h2');const child=wrap.querySelector(':scope > .section-head + .website-form-entry, :scope > .section-head + .gridcards, :scope > .section-head + .team-grid, :scope > .section-head + .programs, :scope > .section-head + .donation-panel, :scope > .section-head + .contact-grid, :scope > .section-head + .programme-related-grid, :scope > .section-head + .section-intro, :scope > .section-head + .searchbox, :scope > .section-head + .join-grid');return head&&child&&!wrap.closest('[hidden]')?[[head.getBoundingClientRect().x,child.getBoundingClientRect().x,wrap.parentElement.className]]:[]})""")
                    for hx,cx,section_name in aligned:
                        assert abs(hx-cx)<=1.1,(theme,w,path,section_name,hx,cx)
                    if path=='donate':
                        expect(page.locator('.donation-panel')).to_be_visible()
                        expect(page.locator('.donation-panel .actions a')).to_have_count(2)
                    if theme=='editorial' and path:
                        screenshot(page,f'compact-{path}-{w}.png')
                    if theme=='master':
                        assert page.locator('body').evaluate('(el)=>getComputedStyle(el).backgroundColor')=='rgb(255, 253, 248)'
                        assert page.locator('footer').evaluate('(el)=>getComputedStyle(el).backgroundColor')=='rgb(35, 35, 76)'
                        assert donation.evaluate('(el)=>getComputedStyle(el).color')=='rgb(255, 255, 255)'
                        if path: screenshot(page,f'master-{path}-{w}.png')
                    if path in ('volunteer','internship-program','contact','partnerships'):
                        form=page.locator('main .website-form')
                        expect(form).to_have_count(1)
                        group=page.locator('main .form-section')
                        expect(group).to_have_count(1)
                        heading=group.locator('.section-head h2').bounding_box()
                        card=group.locator('.website-form-entry').bounding_box()
                        assert heading and card and abs(heading['x']-card['x'])<=1,(theme,w,path,heading,card)
                        assert 0<=card['y']-heading['y']-heading['height']<=24,(theme,w,path,heading,card)
                        assert card['width']<=850.1 and abs(card['x']+card['width']/2-w/2)<=1.5,(theme,w,path,card)
                        field_grid=form.locator('.website-fields').bounding_box()
                        assert field_grid
                        # Each visible row fills the grid: no abandoned half-width cell.
                        rows=form.locator('.website-fields > *').evaluate_all("""els=>els.map(el=>{const b=el.getBoundingClientRect();return [b.x,b.y,b.width]})""")
                        groups={}
                        for x,y,width in rows: groups.setdefault(round(y),[]).append((x,width))
                        for row in groups.values():
                            assert abs(min(x for x,width in row)-field_grid['x'])<=1.1,(theme,w,path,row,field_grid)
                            assert abs(max(x+width for x,width in row)-(field_grid['x']+field_grid['width']))<=1.1,(theme,w,path,row,field_grid)
                        if path=='contact':
                            contact_heading=page.locator('.contact-details-section .section-head h2').bounding_box()
                            contact_grid=page.locator('.contact-grid').bounding_box()
                            assert contact_heading and contact_grid and abs(contact_heading['x']-contact_grid['x'])<=1
                        if theme in ('editorial','master'):
                            screenshot(page,f'form-alignment-{theme}-{path}-{w}.png')
                        expect(form.get_by_label('Contact person' if path=='partnerships' else 'Full name')).to_be_visible()
                        expect(form.get_by_role('button')).to_have_count(1)
                        expect(form.locator('.website-submit')).to_have_text({'contact':'Send enquiry','partnerships':'Submit partnership enquiry'}.get(path,'Submit application'))
                        if path=='partnerships':
                            expect(form.locator('select[name="partnership_type"]')).to_be_visible()
                            expect(form.locator('select[name="partnership_type"] option')).to_have_count(7)
                        expect(form.locator('a[href^="mailto:"]')).to_have_count(0)
                        if path=='contact':
                            assert page.locator('main a[href^="mailto:"]').count()>0, 'Direct contact email must remain available'
                        expect(form.locator('[name="consent"]')).to_be_visible()
                        expect(page.locator('.legacy-form-link')).to_have_count(0)
                        import re
                        endpoint=str(settings.get('website_form_endpoint') or '').strip()
                        configured=bool(re.fullmatch(r'https://script\.google\.com/macros/s/[A-Za-z0-9_-]+/exec',endpoint))
                        if configured:
                            expect(form.locator('.website-submit')).to_be_enabled()
                            expect(form).to_have_attribute('action',endpoint)
                        else:
                            expect(form.locator('.website-submit')).to_be_disabled()
                    if path in ('sky','swwa','coat'):
                        data=json.loads((ROOT/f'content/{path}.json').read_text())
                        selected=data.get('image') or []
                        expect(page.locator('.programme-photo img')).to_have_count(int(bool(selected)))
                        if selected:
                            expected=('../'+selected[0].lstrip('/')) if selected[0].startswith('/uploads/') else selected[0]
                            expect(page.locator('.programme-photo img')).to_have_attribute('src',expected)
                        expect(page.locator('.programme-group')).to_have_count(4)
                        expect(page.locator('.programme-item')).to_have_count(sum(len(g.get('items') or []) for g in data['sections']))
                        expect(page.locator('.programme-nav a')).to_have_count(4)
                        page_heading=page.locator('.page-head h1').bounding_box()
                        overview_heading=page.locator('.programme-overview h2').bounding_box()
                        programme_nav=page.locator('.programme-nav').bounding_box()
                        first_panel=page.locator('.programme-group').first.bounding_box()
                        assert page_heading and overview_heading and programme_nav and first_panel
                        assert max(x['x'] for x in (page_heading,overview_heading,programme_nav,first_panel))-min(x['x'] for x in (page_heading,overview_heading,programme_nav,first_panel))<=1.1,(theme,w,path,page_heading,overview_heading,programme_nav,first_panel)
                        activity=page.locator('.programme-group').filter(has=page.locator('ol.programme-items.activities'))
                        expect(activity).to_have_count(1)
                        expect(activity.locator('h2')).to_have_count(1)
                        expect(activity.locator('ol > li > h3')).to_have_count({'coat':6,'sky':4,'swwa':3}[path])
                        assert activity.locator('ol').evaluate("(el)=>getComputedStyle(el).listStyleType")=='decimal'
                        assert activity.locator('li').first.evaluate("(el)=>getComputedStyle(el).borderTopWidth")=='0px'
                        assert page.locator('.programme-nav').evaluate("(el)=>getComputedStyle(el).position")=='static'

                        # Each major section has its own visual panel; activities stay grouped.
                        panels=page.locator('.programme-group')
                        assert panels.nth(0).evaluate("(el)=>getComputedStyle(el).backgroundColor")!=activity.evaluate("(el)=>getComputedStyle(el).backgroundColor")
                        assert activity.evaluate("(el)=>parseFloat(getComputedStyle(el).paddingLeft)")>=17
                        assert activity.evaluate("(el)=>getComputedStyle(el).borderLeftWidth")=='4px'
                        assert activity.locator('li').first.evaluate("(el)=>getComputedStyle(el).backgroundColor")=='rgba(0, 0, 0, 0)'
                        assert page.locator('.programme-nav a').first.evaluate("(el)=>parseFloat(getComputedStyle(el).paddingLeft)")>=11
                        # No ghost timeline connectors: the old :not(:last-child)::after
                        # had higher specificity and was positioned against the panel.
                        for item in page.locator('.programme-item').all():
                            for pseudo in ('::before','::after'):
                                assert item.evaluate('(el,pseudo)=>getComputedStyle(el,pseudo).content',pseudo) in ('none','normal'),(path,theme,w,pseudo)
                        styles=panels.evaluate_all("(els)=>els.map(el=>{const s=getComputedStyle(el);return [s.borderLeftWidth,s.borderLeftColor,s.paddingLeft,s.borderRadius]})")
                        assert len({tuple(s) for s in styles})==1,(path,theme,w,styles)
                        for g in page.locator('.programme-group').all():
                            bounds=g.bounding_box()
                            assert bounds and bounds['x']>=20 and bounds['x']+bounds['width']<=w-19,(path,w,bounds)
                        expect(page.locator('.programme-cta a')).to_have_count(2)
                        expect(page.locator('.programme-related')).to_have_count(2)
                        if theme=='editorial':
                            page.locator('.programme-nav a').nth(2).click()
                            assert page.url.endswith('#programme-section-3')
                            screenshot(page,f'{path}-{w}.png')
                    if path=='gallery':
                        albums=json.loads((ROOT/'content/gallery.json').read_text())['albums']
                        expect(page.locator('.gallery [data-filter]')).to_have_count(len(albums))
                        expect(page.locator('.gallery .photo-link')).to_have_count(sum(len(set(a.get('images') or [])) for a in albums))
                        expect(page.locator('.gallery .album-cover')).to_have_count(sum(bool(a.get('images')) for a in albums))
                    if path=='team':
                        members=json.loads((ROOT/'content/team.json').read_text())['members']
                        expect(page.locator('.team-member')).to_have_count(len(members))
                        expect(page.locator('.team-member .placeholder')).to_have_count(0)
                        expect(page.locator('.team-testimony')).to_have_count(sum(bool(str(m.get('testimony') or '').strip()) for m in members))
                        assert page.locator('.team-member h3').all_text_contents()==[m['name'] for m in members]
                        for card,member in zip(page.locator('.team-member').all(),members):
                            expect(card.locator('.team-photo')).to_have_count(1 if member.get('image') else 0)
                            if str(member.get('testimony') or '').strip():
                                expect(card.locator('.team-testimony p')).to_have_text(member['testimony'].strip())
                        if theme=='editorial': screenshot(page,f'team-{w}.png')
                    if path=='admin':
                        expect(page.get_by_role('link',name='Sign in to Pages CMS')).to_have_attribute('href','https://app.pagescms.org/')
                    if path:
                        head=page.locator('.page-head h1')
                        assert head.count()==1,(theme,w,path)
                        box=head.bounding_box()
                        font=head.evaluate('(el)=>parseFloat(getComputedStyle(el).fontSize)')
                        assert box and box['x']>=20 and font<=48.01,(theme,w,path,box,font)
                        for block in page.locator('.reading-block, main .wrap.section').all():
                            bounds=block.bounding_box()
                            if bounds:
                                assert bounds['x']>=20 or block.evaluate('(el)=>parseFloat(getComputedStyle(el).paddingLeft)')>=20,(theme,w,path,bounds)
                        if path=='about':
                            first=page.locator('.reading-block h2').first.bounding_box()
                            para=page.locator('.reading-block p').first.bounding_box()
                            cta=page.locator('.inner-cta h2').bounding_box()
                            assert first and para and cta
                            assert abs(first['x']-box['x'])<=1 and abs(para['x']-box['x'])<=1 and abs(cta['x']-box['x'])<=1,(theme,w,first,para,cta,box)
                            assert para['width']<=min(w-40,900),(theme,w,para)
                            assert page.locator('.page-head').bounding_box()['height']<=300,(theme,w)
                            screenshot(page,f'about-{theme}-{w}.png')
                    if not path:
                        hero=page.locator('.hero h1')
                        spacing=hero.evaluate('(el)=>parseFloat(getComputedStyle(el).letterSpacing)||0')
                        words=hero.evaluate('(el)=>parseFloat(getComputedStyle(el).wordSpacing)||0')
                        font=hero.evaluate('(el)=>parseFloat(getComputedStyle(el).fontSize)')
                        assert spacing>=0 and words>=0 and font<=70,(theme,w,spacing,words,font)
                        image=page.locator('.hero-slider').bounding_box()
                        copy=page.locator('.hero-copy').bounding_box()
                        quick=page.locator('.hero-quicklinks')
                        assert image and copy
                        if theme=='roots':
                            assert image['y']+image['height']<=copy['y']+1,(theme,w,image,copy)
                            assert page.locator('.mission').bounding_box()['y']<page.locator('.programme-section').bounding_box()['y']
                            expect(quick).to_be_hidden()
                        elif theme=='hope':
                            expect(quick).to_be_visible()
                            assert image['y']>=max(copy['y']+copy['height'],quick.bounding_box()['y']+quick.bounding_box()['height'])-1
                        else:
                            expect(quick).to_be_hidden()
                            if w>720: assert image['x']>copy['x']+copy['width']-1
                            else: assert image['y']>=copy['y']+copy['height']-1
                        hero_background=page.locator('.hybrid-hero').evaluate("(el)=>getComputedStyle(el).backgroundImage")
                        if theme=='editorial':
                            assert hero_background.endswith('/assets/world-map-overlay.svg")'),(theme,w,hero_background)
                            assert page.locator('.hybrid-hero').evaluate("""async el=>{const src=getComputedStyle(el).backgroundImage.slice(5,-2);const image=new Image();image.src=src;try{await image.decode();return image.naturalWidth===1080&&image.naturalHeight===435}catch{return false}}""")
                            assert page.locator('.impact-section').evaluate("(el)=>getComputedStyle(el).backgroundImage")=='none'
                            expect(page.locator('.slide-message.is-active .actions a').first).to_be_visible()
                            screenshot(page,f'hero-world-map-{w}.png')
                        else:
                            assert 'world-map-overlay.svg' not in hero_background,(theme,w,hero_background)
                        if theme=='master':
                            assert hero_background=='none'
                            assert page.locator('.hero').evaluate('(el)=>getComputedStyle(el).backgroundColor')=='rgb(248, 243, 233)'
                            assert 'Georgia' in page.locator('.slide-message h2').first.evaluate('(el)=>getComputedStyle(el).fontFamily')
                            assert page.locator('.hero-slider').evaluate('(el)=>getComputedStyle(el).boxShadow')=='none'
                            assert page.locator('.impact-section').bounding_box()['y']<page.locator('.programme-section').bounding_box()['y']
                            expect(page.locator('.slide-message.is-active .actions a')).to_have_count(2)
                        if theme=='editorial':
                            assert page.locator('.hero').evaluate("(el)=>getComputedStyle(el).backgroundColor")=='rgb(19, 44, 64)'
                            assert page.locator('.impact-section').bounding_box()['y']<page.locator('.programme-section').bounding_box()['y']
                            assert page.locator('.programme-section').bounding_box()['y']<page.locator('.mission').bounding_box()['y']
                            expect(page.locator('.slide-message.is-active .actions a')).to_have_count(2)
                            # The permanent site H1 is pale blue; the changing H2 messages are white.
                            assert page.locator('.hero-site-heading').evaluate("(el)=>getComputedStyle(el).color")=='rgb(229, 237, 242)'
                            assert page.locator('.slide-message h2').evaluate_all("(els)=>els.every(el=>getComputedStyle(el).color==='rgb(255, 255, 255)')")
                            assert page.locator('.program-image img').first.evaluate("(el)=>getComputedStyle(el).objectFit")=='contain'
                        config=json.loads((ROOT/'content/settings.json').read_text())
                        impact=page.locator('.impact-stat')
                        valid_impact=[x for x in (config.get('impact') or []) if x.get('value') is not None and str(x['value']).strip() and str(x.get('label') or '').strip()]
                        expect(impact).to_have_count(len(valid_impact))
                        assert impact.locator('.impact-value').all_text_contents()==[str(x['value']).strip() for x in valid_impact]
                        assert impact.locator('.impact-label').all_text_contents()==[str(x['label']).strip() for x in valid_impact]
                        expect(page.locator('.supporter-tile')).to_have_count(len(config['supporters']))
                        assert page.locator('.supporter-name').all_text_contents()==[x['name'] for x in config['supporters']]
                        expect(page.locator('.hero-slide.is-active img')).to_be_visible()
                        assert page.locator('.hero-slide.is-active img').evaluate('(i)=>i.complete&&i.naturalWidth>0')
                        expect(page.locator('.slide-tile:visible')).to_have_count(3 if not page.locator('.slide-tile[data-start]:visible').count() else 4)
                        expect(page.locator('.slide-message.is-active')).to_have_count(1)
                        assert page.locator('.slide-message:not(.is-active)').evaluate_all('(els)=>els.every(el=>el.inert)')
                        assert page.locator('.slide-tile:visible').first.bounding_box()['height']>=44
                        screenshot(page,f'{theme}-{w}.png')
                        # Every eligible CMS slide must fill the media row edge to edge,
                        # preserve photo proportions, and remain separate from its caption.
                        frame=page.locator('.hero-slider').bounding_box()
                        assert frame['width']<= (620.1 if theme in ('roots','hope') else 470.1),(theme,w,frame)
                        tiles=page.locator('.slide-tile:visible')
                        for tile in tiles.all():
                            target=tile.get_attribute('data-go')
                            tile.click()
                            expect(page.locator('.hero-slide.is-active')).to_have_attribute('data-slide',target)
                            slide=page.locator('.hero-slide.is-active')
                            photo=slide.locator('img')
                            expect(photo).to_be_visible()
                            assert photo.evaluate("async i=>{try{await i.decode();return i.naturalWidth>0&&i.naturalHeight>0}catch{return false}}"),(theme,w,active(page))
                            geometry=photo.evaluate("""i=>{
                                const r=i.getBoundingClientRect(),c=i.nextElementSibling.getBoundingClientRect(),s=getComputedStyle(i),f=i.parentElement.getBoundingClientRect();
                                const p=[s.paddingTop,s.paddingRight,s.paddingBottom,s.paddingLeft].map(parseFloat);
                                const scale=Math.max(r.width/i.naturalWidth,r.height/i.naturalHeight);
                                return {padding:p,fit:s.objectFit,position:s.objectPosition,focus:i.parentElement.dataset.focus,
                                    photoTop:r.top,photoLeft:r.left,photoRight:r.right,photoBottom:r.bottom,
                                    frameTop:f.top,frameLeft:f.left,frameRight:f.right,frameBottom:f.bottom,
                                    captionTop:c.top,captionBottom:c.bottom,
                                    coversWidth:i.naturalWidth*scale>=r.width-.1,
                                    coversHeight:i.naturalHeight*scale>=r.height-.1};
                            }""")
                            assert geometry['padding']==[0,0,0,0] and geometry['fit']=='cover',(theme,w,geometry)
                            positions={'center':'50% 50%','upper':'50% 30%','top':'50% 0%','lower':'50% 75%','left':'0% 50%','right':'100% 50%'}
                            assert geometry['position']==positions[geometry['focus']],(theme,w,geometry)
                            assert geometry['coversWidth'] and geometry['coversHeight'],(theme,w,geometry)
                            for edge in ('Top','Left','Right'):
                                assert abs(geometry['photo'+edge]-geometry['frame'+edge])<=1,(theme,w,edge,geometry)
                            assert abs(geometry['photoBottom']-geometry['captionTop'])<=1 and abs(geometry['captionBottom']-geometry['frameBottom'])<=1,(theme,w,geometry)
                            current_frame=page.locator('.hero-slider').bounding_box()
                            assert abs(current_frame['height']-frame['height'])<=1,(theme,w,frame,current_frame)
                        tiles.first.click()
                assert not errors,(theme,w,errors)
                ctx.close()
            print('PASS: '+theme+' at '+', '.join(str(w) for w,h in viewports)+' pixels, all '+str(len(pages))+' pages',flush=True)
        (OUT/'heading-wrap-audit.json').write_text(json.dumps(wrap_audit,ensure_ascii=False,indent=2),encoding='utf-8')
        (OUT/'visual-review-manifest.json').write_text(json.dumps(review_aliases,indent=2,sort_keys=True),encoding='utf-8')
        assert set(review_aliases.values())==set(review_captures.values())
        assert all((OUT/name).is_file() for name in review_captures.values())
        print(f'Visual review: {len(review_captures)} unique full-page images for {len(review_aliases)} requested views',flush=True)
        print(f'PASS: responsive footer and balanced heading rules; {len(wrap_audit)} residual single-word heading lines (see heading-wrap-audit.json)',flush=True)

        if worker in ('all','interactions'):
            # Simulate an image whose decode is delayed. The old image must remain
            # opaque until ready, and the new image fades ABOVE an opaque underlay.
            ctx,page,errors=setup(browser,1440,900)
            ctx.add_init_script("""(() => {
                const decode=HTMLImageElement.prototype.decode;
                let release;
                const gate=new Promise(resolve=>{release=resolve});
                window.releaseCarouselDecode=release;
                HTMLImageElement.prototype.decode=function(){
                    const result=decode.call(this);
                    return this.closest('.hero-slide[data-slide="1"]') ? Promise.all([result,gate]).then(()=>{}) : result;
                };
            })()""")
            page.goto(base,wait_until='load')
            expect(page.locator('.hero-slide[data-slide="0"]')).to_have_attribute('data-image-state','ready')
            expect(page.locator('.hero-slide[data-slide="1"]')).to_have_attribute('data-image-state','loading')
            page.locator('.slide-tile[data-go="1"]').click()
            expect(page.locator('.hero-slide.is-active')).to_have_attribute('data-slide','0')
            expect(page.locator('.hero-slide.is-active')).to_have_css('opacity','1')
            # A newer selection cancels a pending request; late decode cannot
            # unexpectedly switch the selected message or photo.
            page.locator('.slide-tile[data-go="2"]').click()
            expect(page.locator('.hero-slide.is-active')).to_have_attribute('data-slide','2')
            page.evaluate('window.releaseCarouselDecode()')
            expect(page.locator('.hero-slide[data-slide="1"]')).to_have_attribute('data-image-state','ready')
            expect(page.locator('.hero-slide.is-active')).to_have_attribute('data-slide','2')
            page.locator('.slide-tile[data-go="1"]').click()
            expect(page.locator('.hero-slide.is-active')).to_have_attribute('data-slide','1')
            expect(page.locator('.hero-slide.is-underlay')).to_have_attribute('data-slide','2')
            assert page.locator('.hero-slide.is-underlay').evaluate("s=>getComputedStyle(s).opacity==='1'&&getComputedStyle(s).visibility==='visible'&&s.getAttribute('aria-hidden')==='true'")
            assert page.locator('.hero-slide.is-active').evaluate("s=>parseInt(getComputedStyle(s).zIndex)>parseInt(getComputedStyle(s.parentElement.querySelector('.is-underlay')).zIndex)")
            expect(page.locator('.hero-slide.is-active')).to_have_css('opacity','1')
            assert not errors,errors
            ctx.close()
            print('PASS: decoded image handoff, opaque underlay, and stale selection cancellation')
            # Slider: desktop rotation, paired text/image, persistent pause on manual selection.
            ctx,page,errors=setup(browser,1440,900)
            page.clock.install()
            page.goto(base,wait_until='load')
            page.mouse.move(2,2)
            expect(page.locator('.hybrid-controls')).to_be_visible()
            for slide in page.locator('.hero-slide:not([hidden])').all():
                expect(slide).to_have_attribute('data-image-state',__import__('re').compile('ready|error'))
            first=active(page)
            interval=int(page.locator('.hero-slider').get_attribute('data-interval'))
            assert 5000<=interval<=20000
            assert interval==max(5000,min(20000,int(json.loads((ROOT/'content/home.json').read_text()).get('slider_seconds',5))*1000))
            old_height=page.locator('.hybrid-hero').bounding_box()['height']
            # Default autoplay still pauses on hover before an explicit Play command.
            page.locator('.hero-slider').hover()
            page.clock.fast_forward(interval+100)
            assert active(page)==first, 'Default autoplay must pause on content hover'
            page.mouse.move(2,2)
            page.clock.fast_forward(interval+100)
            assert active(page)!=first, 'Automatic slideshow did not advance'
            second=active(page)
            expect(page.locator('.slide-message.is-active')).to_have_attribute('data-message',second)
            page.get_by_role('button',name='Next slide').click()
            assert active(page)!=second
            page.get_by_role('button',name='Previous slide').click()
            assert active(page)==second
            expect(page.get_by_role('button',name='Start automatic slideshow')).to_be_visible()
            page.mouse.move(2,2)
            page.locator('h1').click()
            paused=active(page)
            page.clock.fast_forward(interval+500)
            assert active(page)==paused
            page.locator('.slide-tile:visible').first.click()
            assert active(page)==first
            expect(page.locator('.slide-message.is-active')).to_have_attribute('data-message',first)
            assert abs(page.locator('.hybrid-hero').bounding_box()['height']-old_height)<=2
            page.keyboard.press('ArrowRight')
            assert active(page)!=first
            expect(page.locator('.slide-tile').first).to_be_focused()
            paused=active(page)
            play=page.locator('.slider-toggle')
            play.click()
            expect(play).to_have_text('Pause')
            expect(play).to_be_focused()
            # Immediate visible response and continued rotation with pointer and focus
            # on the control. Explicit Play also overrides incidental mouse hover.
            assert active(page)!=paused, 'Play must advance immediately'
            playing=active(page)
            page.clock.fast_forward(interval+100)
            assert active(page)!=playing, 'Play must continue without moving pointer or focus'
            play.click()
            expect(play).to_have_text('Play')
            stopped=active(page)
            page.clock.fast_forward(interval*2+100)
            assert active(page)==stopped, 'Pause must stop automatic rotation'
            play.press('Space')
            expect(play).to_have_text('Pause')
            assert active(page)!=stopped, 'Keyboard Play must advance immediately'
            playing=active(page)
            page.clock.fast_forward(interval+100)
            assert active(page)!=playing, 'Keyboard Play must continue while focused'
            page.locator('.hero-slider').hover()
            hovered=active(page)
            page.clock.fast_forward(interval+100)
            assert active(page)!=hovered, 'Explicit Play must not be suspended by mouse hover'
            page.mouse.move(2,2)
            page.locator('.slide-message.is-active .actions a').first.focus()
            focused=active(page)
            page.clock.fast_forward(interval+100)
            assert active(page)==focused, 'Focus on slide content must pause rotation'
            play.focus()
            page.clock.fast_forward(interval+100)
            assert active(page)!=focused, 'Moving focus to controls must resume rotation'
            # Refreshing event eligibility in a visible tab must not restart the
            # countdown. Exercise the same handler used by the periodic refresh.
            play.click()
            expect(play).to_have_text('Play')
            play.click()
            expect(play).to_have_text('Pause')
            before_refresh=active(page)
            page.clock.fast_forward(interval-2000)
            assert active(page)==before_refresh, 'Slide advanced before its full interval'
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            page.clock.fast_forward(2500)
            assert active(page)!=before_refresh, 'Event refresh must preserve the scheduled rotation'
            config=json.loads((ROOT/'content/settings.json').read_text())
            if config['impact']:
                page.locator('.impact-grid').scroll_into_view_if_needed()
                page.clock.run_for(1200)
                expect(page.locator('.impact-value').first).to_have_text(str(config['impact'][0]['value']),timeout=4000)
            # Explicit QA preview remains possible, but bare URLs always use CMS default.
            default_theme=json.loads((ROOT/'content/settings.json').read_text()).get('theme','editorial')
            page.goto(base+'?theme=hope')
            expect(page.locator('body')).to_have_attribute('data-theme','hope')
            expect(page.locator('.theme-preview')).to_have_count(0)
            page.goto(base+'?theme=master')
            expect(page.locator('body')).to_have_attribute('data-theme','master')
            page.evaluate("sessionStorage.setItem('prathibha-preview-theme','roots')")
            page.goto(base+'project/')
            expect(page.locator('body')).to_have_attribute('data-theme',default_theme)
            page.goto(base)
            expect(page.locator('body')).to_have_attribute('data-theme',default_theme)
            expect(page.locator('.theme-preview')).to_have_count(0)
            expect(page.locator('.hero-quicklinks')).to_be_hidden() if default_theme!='hope' else expect(page.locator('.hero-quicklinks')).to_be_visible()
            # Search results and gallery filtering.
            page.goto(base+'search/')
            page.locator('#site-search').fill('volunteer')
            expect(page.locator('#results a').first).to_be_visible()
            assert 'volunteer' in page.locator('#results').inner_text().lower()
            page.goto(base+'gallery/')
            page.locator('#gallery-filter').fill('dental')
            expect(page.locator('.gallery [data-filter]:visible')).to_have_count(1)
            assert 'dental' in page.locator('.gallery [data-filter]:visible').inner_text().lower()
            assert not errors,errors
            ctx.close()
            print('PASS: automatic rotation, manual navigation, pause/play, CMS default theme and explicit QA preview, search, album filtering')
            # The real saved CMS entries must be visible in the rendered events list,
            # including with JavaScript disabled. Compare browser state to static HTML.
            for scripting in (False,True):
                ctx=browser.new_context(viewport={'width':390,'height':844},java_script_enabled=scripting)
                ctx.route('**/*',intercept)
                page=ctx.new_page()
                page.goto(base+'events/')
                # The static HTML and JS use the same IST day, independent of visitor timezone.
                from datetime import datetime
                from zoneinfo import ZoneInfo
                today=datetime.now(ZoneInfo('Asia/Kolkata')).date().isoformat()
                upcoming=page.locator('.event-upcoming-list .event-list-card')
                archived=page.locator('.event-past-list .event-list-card')
                assert upcoming.evaluate_all("(els,today)=>els.every(el=>el.dataset.eventArchived==='false'&&el.dataset.eventDate>=today)",today)
                assert archived.evaluate_all("(els,today)=>els.every(el=>el.dataset.eventArchived==='true'||el.dataset.eventDate<today)",today)
                assert page.locator('.no-upcoming').is_visible()==(upcoming.count()==0)
                assert page.locator('.no-past').is_visible()==(archived.count()==0)
                for card in upcoming.all(): expect(card).to_be_visible()
                page.goto(base)
                active_features=page.locator('.event-feature-card:visible')
                assert active_features.evaluate_all("(els,today)=>els.every(el=>el.dataset.eventStart<=today&&today<=el.dataset.eventEnd)",today)
                if active_features.count():
                    expect(page.locator('.upcoming-events')).to_be_visible()
                no_overflow(page,'real CMS event presentation')
                ctx.close()
            print('PASS: actual CMS upcoming and past events visible with and without JavaScript')
            # Native forms: simulate the approved cross-origin acknowledgement;
            # no live Google service or real personal data is used in CI.
            import tempfile, shutil, subprocess, sys
            from urllib.parse import parse_qs
            with tempfile.TemporaryDirectory() as folder:
                fixture=Path(folder)
                for name in ('content','assets','scripts'):
                    shutil.copytree(ROOT/name,fixture/name)
                (fixture/'uploads').mkdir()
                data=json.loads((fixture/'content/settings.json').read_text())
                endpoint='https://script.google.com/macros/s/CI_fixture/exec'
                data['website_form_endpoint']=endpoint
                (fixture/'content/settings.json').write_text(json.dumps(data))
                subprocess.run([sys.executable,str(fixture/'scripts/build.py')],check=True,capture_output=True)
                ctx,page,errors=setup(browser,390,844,'reduce')
                markup=(fixture/'dist/contact/index.html').read_text()
                page.route(base+'contact/',lambda route:route.fulfill(status=200,content_type='text/html',body=markup))
                received=[]
                def acknowledge(route):
                    fields=parse_qs(route.request.post_data or '')
                    received.append(fields)
                    payload=json.dumps({'type':'pratibha-form-result','requestId':fields['request_id'][0],'status':'accepted'})
                    route.fulfill(status=200,content_type='text/html',body='<script>window.parent.postMessage('+payload+',"*")</script>')
                page.route(endpoint,acknowledge)
                page.goto(base+'contact/')
                form=page.locator('.website-form')
                form.locator('[name="full_name"]').fill('CI fixture')
                form.locator('[name="email"]').fill('test@example.org')
                form.locator('[name="message"]').fill('Automated test, not an actual enquiry')
                form.locator('[name="consent"]').check()
                form.locator('.website-submit').click()
                expect(form.locator('.website-form-status')).to_have_text('Thank you! Your details have been received by Pratibha Foundation.')
                assert len(received)==1 and received[0]['form_kind']==['contact']
                expect(form.locator('[name="full_name"]')).to_have_value('')
                assert page.url==base+'contact/'
                partner_markup=(fixture/'dist/partnerships/index.html').read_text()
                page.route(base+'partnerships/',lambda route:route.fulfill(status=200,content_type='text/html',body=partner_markup))
                page.goto(base+'partnerships/')
                form=page.locator('.website-form')
                form.locator('[name="organisation"]').fill('CI organisation')
                form.locator('[name="full_name"]').fill('CI contact')
                form.locator('[name="email"]').fill('test@example.org')
                form.locator('[name="phone"]').fill('9426233488')
                form.locator('[name="partnership_type"]').select_option('Corporate CSR')
                form.locator('[name="message"]').fill('Automated partnership fixture')
                form.locator('[name="consent"]').check()
                form.locator('.website-submit').click()
                expect(form.locator('.website-form-status')).to_have_text('Thank you! Your details have been received by Pratibha Foundation.')
                assert len(received)==2 and received[1]['form_kind']==['partnerships']
                assert received[1]['partnership_type']==['Corporate CSR']
                expect(form.locator('[name="organisation"]')).to_have_value('')
                assert page.url==base+'partnerships/'
                assert not errors,errors
                ctx.close()
            print('PASS: native form submits in place, waits for verified acknowledgement and retains page')
            # Generated, isolated event fixtures: promotion, date cutoff, archive and dismissal.
            import tempfile, shutil, subprocess, sys
            from datetime import datetime, timezone
            with tempfile.TemporaryDirectory() as folder:
                fixture=Path(folder)
                for name in ('content','assets','scripts'):
                    shutil.copytree(ROOT/name,fixture/name)
                (fixture/'uploads').mkdir()
                data=json.loads((fixture/'content/events.json').read_text())
                event={'event_id':'scheduled-fixture','title':'Scheduled fixture','date':'2030-01-02','description':'A test event only.','status':'Published','image':['/uploads/slider-test-education.svg'],'registration_url':'https://example.org/register','registration_deadline':'2030-01-01','promotion_start':'2030-01-01','promotion_end':'2030-01-02','feature_home':True,'feature_slider':True,'announcement_bar':True,'popup':True}
                data['events']=[event,dict(event,event_id='later-fixture',title='Later fixture',date='2030-01-03',promotion_end='2030-01-03',popup=False)]
                (fixture/'content/events.json').write_text(json.dumps(data),encoding='utf-8')
                subprocess.run([sys.executable,str(fixture/'scripts/build.py')],check=True,capture_output=True)
                markup=(fixture/'dist/index.html').read_text()
                event_markup=(fixture/'dist/events/index.html').read_text()
                cases=[(datetime(2029,12,31,18,29,tzinfo=timezone.utc),3,0,0),(datetime(2029,12,31,18,30,tzinfo=timezone.utc),4,2,2),(datetime(2030,1,1,18,30,tzinfo=timezone.utc),4,2,0),(datetime(2030,1,2,18,30,tzinfo=timezone.utc),4,1,0),(datetime(2030,1,3,18,30,tzinfo=timezone.utc),3,0,0)]
                for moment,count,features,registrations in cases:
                    ctx,page,errors=setup(browser,1440,900,'reduce')
                    page.clock.install(time=moment)
                    page.route(base,lambda route: route.fulfill(status=200,content_type='text/html',body=markup))
                    page.route(base+'events/',lambda route: route.fulfill(status=200,content_type='text/html',body=event_markup))
                    page.goto(base)
                    expect(page.locator('.slide-tile:visible')).to_have_count(count)
                    expect(page.locator('.event-feature-card:visible')).to_have_count(features)
                    expect(page.locator('.event-feature-card .event-register:visible')).to_have_count(registrations)
                    expect(page.locator('.event-announcement:visible')).to_have_count(int(features>0))
                    if features==2:
                        page.clock.fast_forward(3000)
                        expect(page.locator('.event-popup[open]')).to_have_count(1)
                        page.keyboard.press('Escape')
                        expect(page.locator('.event-popup[open]')).to_have_count(0)
                        page.reload()
                        page.clock.fast_forward(3000)
                        expect(page.locator('.event-popup[open]')).to_have_count(0)
                        page.locator('.event-dismiss-bar:visible').click()
                        expect(page.locator('.event-announcement:visible')).to_have_count(1)
                        page.locator('.event-dismiss-bar:visible').click()
                        expect(page.locator('.event-announcement:visible')).to_have_count(0)
                        page.locator('.slide-tile[data-start]:visible').click()
                        expect(page.locator('.slide-message.is-active h2')).to_have_text('Scheduled fixture')
                    page.goto(base+'events/')
                    expected_past=2 if count==3 and moment.year==2030 else 1 if features==1 else 0
                    expect(page.locator('.event-past-list .event-list-card')).to_have_count(expected_past)
                    expect(page.locator('.event-upcoming-list .event-list-card')).to_have_count(2-expected_past)
                    assert not errors,errors
                    ctx.close()
                # Confirm the full event feature fits narrow screens without overflow.
                ctx,page,errors=setup(browser,360,800,'reduce')
                page.clock.install(time=datetime(2030,1,1,12,tzinfo=timezone.utc))
                page.route(base,lambda route: route.fulfill(status=200,content_type='text/html',body=markup))
                page.goto(base)
                no_overflow(page,'event promotion mobile')
                page.clock.fast_forward(3000)
                expect(page.locator('.event-popup[open]')).to_have_count(1)
                no_overflow(page,'event popup mobile')
                page.get_by_role('button',name='Close event announcement').click()
                expect(page.locator('.event-popup[open]')).to_have_count(0)
                assert not errors,errors
                ctx.close()
            print('PASS: unified event surfaces, IST deadlines, archive, modal session dismissal and mobile layout')
            # No JavaScript: permanent first message and programme links remain available.
            ctx=browser.new_context(viewport={'width':360,'height':800},java_script_enabled=False)
            page=ctx.new_page()
            page.goto(base)
            expect(page.locator('.slide-message.is-active h2')).to_be_visible()
            expect(page.locator('.program .more')).to_have_count(3)
            expect(page.locator('.hybrid-controls')).to_be_hidden()
            ctx.close()
            # Mobile menu keyboard and navigation.
            ctx,page,errors=setup(browser,390,844,'reduce')
            page.goto(base)
            menu=page.locator('.menu')
            expect(menu).to_be_visible()
            expect(menu).to_have_attribute('aria-expanded','false')
            menu.click()
            expect(menu).to_have_attribute('aria-expanded','true')
            expect(page.locator('#navigation')).to_be_visible()
            page.keyboard.press('Escape')
            expect(menu).to_have_attribute('aria-expanded','false')
            menu.click()
            page.locator('#navigation').get_by_role('link',name='Our work').click()
            expect(page.locator('main h1')).to_have_text('Our programmes')
            no_overflow(page,'mobile programme page')
            page.goto(base)
            expect(page.get_by_role('button',name='Start automatic slideshow')).to_be_visible()
            assert not errors,errors
            ctx.close()
            # Mobile manual by default even without reduced motion.
            ctx,page,errors=setup(browser,390,844)
            page.clock.install()
            page.goto(base)
            expect(page.get_by_role('button',name='Start automatic slideshow')).to_be_visible()
            first=active(page)
            page.clock.fast_forward(25000)
            assert active(page)==first
            expect(page.locator('.hero-slide[data-slide="1"]')).to_have_attribute('data-image-state',__import__('re').compile('ready|error'))
            page.locator('.hybrid-hero').evaluate("""el=>{for(const [type,x,y] of [['touchstart',260,200],['touchend',90,205]]){const event=new Event(type,{bubbles:true});Object.defineProperty(event,'changedTouches',{value:[{clientX:x,clientY:y}]});el.dispatchEvent(event);}}""")
            assert active(page)!=first
            expect(page.locator('.slide-message.is-active')).to_have_attribute('data-message',active(page))
            for slide in page.locator('.hero-slide:not([hidden])').all():
                expect(slide).to_have_attribute('data-image-state',__import__('re').compile('ready|error'))
            stopped=active(page)
            play=page.locator('.slider-toggle')
            play.click()
            expect(play).to_have_text('Pause')
            assert active(page)!=stopped, 'Mobile Play must advance immediately'
            playing=active(page)
            interval=int(page.locator('.hero-slider').get_attribute('data-interval'))
            page.clock.fast_forward(interval+100)
            assert active(page)!=playing, 'Mobile explicit Play must keep rotating'
            play.click()
            expect(play).to_have_text('Play')
            stopped=active(page)
            page.clock.fast_forward(interval+100)
            assert active(page)==stopped, 'Mobile Pause must stop rotation'
            assert not errors,errors
            ctx.close()
            print('PASS: mobile navigation, manual rotation, swipe, explicit Play/Pause and reduced motion')
            # Real wall-clock regression (no page.clock): exercise exactly what
            # a visitor experiences, including the configured 5–20s interval.
            ctx,page,errors=setup(browser,1440,900)
            page.goto(base,wait_until='load')
            for slide in page.locator('.hero-slide:not([hidden])').all():
                expect(slide).to_have_attribute('data-image-state',__import__('re').compile('ready|error'))
            play=page.locator('.slider-toggle')
            if play.inner_text()=='Pause': play.click()
            expect(play).to_have_text('Play')
            count=page.locator('.slide-tile:visible').count()
            assert count>=3
            before=active(page)
            play.click()
            expect(play).to_have_text('Pause')
            expect(page.locator('.hero-slide.is-active')).not_to_have_attribute('data-slide',before,timeout=1500)
            playing=active(page)
            interval=int(page.locator('.hero-slider').get_attribute('data-interval'))
            page.locator('.hero-slider').hover()
            expect(page.locator('.hero-slide.is-active')).not_to_have_attribute('data-slide',playing,timeout=interval+2000)
            play.click()
            expect(play).to_have_text('Play')
            stopped=active(page)
            # Accelerate ONLY after the real-time run has been observed to
            # verify the stopped state over multiple nominal intervals.
            page.clock.install()
            page.clock.fast_forward(interval*2+100)
            assert active(page)==stopped, 'Real-time Play/Pause must leave no queued rotation'
            assert not errors,errors
            ctx.close()
            print('PASS: real-time Play response and rotation without fake clock')
        browser.close()
except Exception:
    # Collect a failure screenshot even on fast runs when the current page is still open.
    try:
        if 'page' in locals() and not page.is_closed():
            page.screenshot(path=str(OUT/'failure.png'),full_page=True,timeout=3000)
    except Exception:
        pass
    raise
finally:
    server.shutdown()
