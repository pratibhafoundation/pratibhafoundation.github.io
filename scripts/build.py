from pathlib import Path
import json, html, shutil, re, hashlib
from urllib.parse import urlsplit, quote
from datetime import date, datetime
from zoneinfo import ZoneInfo
BUILD_IST_DAY=datetime.now(ZoneInfo('Asia/Kolkata')).date().isoformat()
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'dist'
C={p.stem:json.loads(p.read_text(encoding='utf-8')) for p in (ROOT/'content').glob('*.json')}; S=C['settings']; H=C['home']; PROGRAMS=[C[x] for x in ('sky','swwa','coat')]
e=lambda v:html.escape(str(v or ''),quote=True)
NAV=[('','Home'),('about','About us'),('project','Our work'),('gallery','Gallery'),('events','Events'),('contact','Contact')]
def url(v,base):
    v=str(v or '').strip()
    if v.startswith('https://') and urlsplit(v).hostname: return e(v)
    if v.startswith('/uploads/') and '..' not in v.split('/'): return e(base+v.lstrip('/'))
    return ''
# Local inline icons: no third-party fonts, trackers or scripts.
SOCIAL_ICONS={
    'facebook':'<path fill="currentColor" d="M14 21v-8h2.8l.4-3H14V8c0-.9.3-1.5 1.6-1.5H17V3.8c-.5-.1-1.3-.2-2.4-.2-2.5 0-4.1 1.5-4.1 4.2V10H8v3h2.5v8z"/>',
    'instagram':'<rect x="3" y="3" width="18" height="18" rx="5" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="12" r="4" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="17.5" cy="6.7" r="1.2" fill="currentColor"/>',
    'linkedin':'<path fill="currentColor" d="M4 9h3v11H4zM5.5 4a1.8 1.8 0 1 0 0 3.6 1.8 1.8 0 0 0 0-3.6M10 9h3v1.5c.7-1.1 1.8-1.8 3.3-1.8 2.8 0 4.2 1.8 4.2 4.8V20h-3v-5.9c0-1.7-.6-2.7-2-2.7-1.5 0-2.4 1-2.4 2.9V20H10z"/>',
    'youtube':'<rect x="2" y="5" width="20" height="14" rx="4" fill="currentColor"/><path d="m10 9 5 3-5 3z" fill="var(--social-icon-cutout,#132c40)"/>',
    'x':'<path fill="none" stroke="currentColor" stroke-width="2" d="m4 3 16 18M20 3 4 21M4 3h4l12 18h-4z"/>',
    'whatsapp':'<path fill="none" stroke="currentColor" stroke-width="2" d="M4.5 16a9 9 0 1 1 3.5 3.5L3 21z"/><path fill="currentColor" d="M8 7c-2 1 1 8 6 9 2 0 3-2 2-3l-2-1-1 1c-2-1-3-2-3-4l1-1-1-2z"/>',
    'link':'<path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" d="m10 14 4-4M8 15l-1 1a3 3 0 0 1-4-4l4-4a3 3 0 0 1 4 0m2 8a3 3 0 0 0 4 0l4-4a3 3 0 0 0-4-4l-1 1"/>'
}
SOCIAL_DOMAINS={'facebook.com':'facebook','fb.com':'facebook','instagram.com':'instagram','linkedin.com':'linkedin','youtube.com':'youtube','youtu.be':'youtube','twitter.com':'x','x.com':'x','whatsapp.com':'whatsapp','wa.me':'whatsapp'}
def social_icons(base,placement):
    links=[]
    for item in S.get('social_links') or []:
        if not isinstance(item,dict): continue
        value=str(item.get('url') or '').strip()
        label=str(item.get('label') or '').strip()
        try:
            parsed=urlsplit(value)
            if parsed.scheme!='https' or not parsed.hostname or not label or parsed.username or parsed.password: continue
            host=parsed.hostname.lower()
        except ValueError: continue
        network=next((n for domain,n in SOCIAL_DOMAINS.items() if host==domain or host.endswith('.'+domain)),'link')
        icon=SOCIAL_ICONS[network]
        links.append(f'<a class="social-icon" href="{e(value)}" aria-label="{e(label)}" title="{e(label)}"><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false">{icon}</svg></a>')
    return f'<div class="social-links social-{placement}" role="group" aria-label="Follow Pratibha Foundation on social media">{"".join(links)}</div>' if links else ''
def link(path,base): return base+(e(path.strip('/'))+'/' if path else '')
def btn(label,href,style='primary'): return f'<a class="btn {style}" href="{href}">{e(label)}</a>' if href else ''
def pic(v,alt,base,cls='',eager=False):
    u=url(v,base)
    return f'<img class="{cls}" src="{u}" alt="{e(alt)}" {"fetchpriority=high" if eager else "loading=lazy"} decoding="async">' if u else ''
THEMES={'roots':'Community Roots','hope':'Bright Futures','editorial':'Editorial','master':'Master'}
THEME=S.get('theme','editorial') if S.get('theme','editorial') in THEMES else 'editorial'
REV=hashlib.sha256(b''.join(p.read_bytes() for p in sorted((ROOT/'assets').glob('*')) if p.is_file())).hexdigest()[:12]
def slide_image(s, fallback=''):
    raw=s.get('image') or []
    if isinstance(raw,str): raw=[raw]
    return next((v for v in raw if isinstance(v,str) and url(v,'./')),fallback)
def campaign_link(v,base):
    v=str(v or '').strip()
    if v.startswith('https://') and urlsplit(v).hostname: return e(v)
    if v in ('events','project','sky','swwa','coat','volunteer','internship-program','contact','donate','partnerships','stories','gallery','about'): return link(v,base)
    return ''

def parse_day(value):
    try: return date.fromisoformat(str(value))
    except (ValueError,TypeError): return None

def event_records():
    """One public event record for every surface. Drafts are not rendered."""
    records=[]; seen=set()
    for item in C['events'].get('events') or []:
        status=str(item.get('status') or 'draft').strip().lower()
        day=parse_day(item.get('date'))
        if status in ('draft','cancelled','canceled') or not day or not str(item.get('title') or '').strip(): continue
        if status not in ('published','upcoming','past event','completed','registration closed'): continue
        ident=str(item.get('event_id') or '').strip().lower()
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,79}',ident):
            ident=day.isoformat()+'-'+hashlib.sha256(str(item['title']).encode()).hexdigest()[:10]
        if ident in seen: continue
        seen.add(ident)
        start=parse_day(item.get('promotion_start')) if item.get('promotion_start') else date(1900,1,1)
        end=parse_day(item.get('promotion_end')) if item.get('promotion_end') else day
        valid=bool(start and end and start<=end and start<=day)
        deadline=parse_day(item.get('registration_deadline')) if item.get('registration_deadline') else day
        records.append(dict(item,id=ident,day=day.isoformat(),start=start.isoformat() if valid else '',end=min(end,day).isoformat() if valid else '',deadline=min(deadline,day).isoformat() if deadline else '',archived=status in ('past event','completed'),closed=status=='registration closed',photo=slide_image(item)))
    return sorted(records,key=lambda x:(x['day'],x['id']))

def event_is_past(x, today=BUILD_IST_DAY):
    return x['archived'] or x['day']<today

def event_is_active(x, today=BUILD_IST_DAY):
    return not event_is_past(x,today) and bool(x['start']) and x['start']<=today<=x['end']

def event_attrs(x):
    return f'data-event-id="{e(x["id"])}" data-event-date="{x["day"]}" data-event-start="{x["start"]}" data-event-end="{x["end"]}" data-event-deadline="{x["deadline"]}" data-event-archived="{str(x["archived"]).lower()}" data-event-closed="{str(x["closed"]).lower()}"'

def event_detail(x,base):
    return link('events',base)+'#event-'+e(x['id'])

def event_day_label(x):
    day=date.fromisoformat(x['day'])
    return f'{day.day} {day.strftime("%B %Y")}'

def event_meta(x):
    return '<div class="event-meta"><time datetime="'+x['day']+'">'+e(event_day_label(x))+'</time>'+(' · '+e(x['time']) if x.get('time') else '')+(' · '+e(x['location']) if x.get('location') else '')+'</div>'

def event_photo(x,base,defer=False):
    src=url(x['photo'],base)
    return f'<img {"data-event-src" if defer else "src"}="{src}" alt="{e(x.get("image_alt") or x["title"])}" loading="lazy" decoding="async">' if src else ''

def event_actions(x,base,details=True):
    target=campaign_link(x.get('registration_url'),base)
    # Registration links start hidden, even with JavaScript disabled. The
    # provider still controls actual acceptance of registrations.
    reg=f'<a class="btn solid event-register" href="{target}" hidden>Register now</a><span class="event-closed-note" hidden>Registration closed</span>' if target else ''
    return '<div class="actions event-actions">'+reg+(btn('Event details',event_detail(x,base),'secondary') if details else '')+'</div>'

def event_home(base):
    cards=[]; visible=0
    for x in event_records():
        if x['archived'] or x.get('feature_home') is False or not x['start']: continue
        active=event_is_active(x)
        visible+=int(active)
        photo=event_photo(x,base,not active)
        poster='<div class="event-poster">'+photo+'</div>' if photo else ''
        cards.append(f'<article class="event-feature-card{" has-event-photo" if photo else ""}" {event_attrs(x)} data-event-surface="home"{" hidden" if not active else ""}>{poster}<div class="event-feature-copy"><h3>{e(x["title"])}</h3>{event_meta(x)}<p>{e(x.get("description"))}</p>{event_actions(x,base)}</div></article>')
    return '<section class="section upcoming-events" aria-labelledby="upcoming-heading"'+(' hidden' if not visible else '')+'><div class="wrap"><div class="eyebrow">Join us</div><div class="section-head"><h2 id="upcoming-heading">Upcoming events</h2></div><div class="event-feature-list">'+''.join(cards)+'</div><div class="section-end">'+btn('All events',link('events',base),'secondary')+'</div></div></section>' if cards else ''

def event_promotions(base):
    bars=[]; dialogs=[]
    for x in event_records():
        if x['archived'] or not x['start']: continue
        attrs=event_attrs(x); key=e(x['id'])
        if x.get('announcement_bar') is True:
            bars.append(f'<div class="event-announcement" {attrs} data-event-surface="bar" hidden><div class="wrap event-announcement-inner"><a href="{event_detail(x,base)}"><strong>{e(x["title"])}</strong> · {e(event_day_label(x))} · View event →</a><button type="button" class="event-dismiss-bar" aria-label="Dismiss event announcement">×</button></div></div>')
        if x.get('popup') is True:
            photo=event_photo(x,base,True)
            poster='<div class="event-popup-photo">'+photo+'</div>' if photo else ''
            dialogs.append(f'<dialog class="event-popup" {attrs} data-event-surface="popup" aria-labelledby="popup-{key}"><div class="event-popup-head"><span>Special announcement</span><button type="button" class="event-dismiss-popup" aria-label="Close event announcement" autofocus>×</button></div>{poster}<div class="event-popup-copy"><h2 id="popup-{key}">{e(x["title"])}</h2>{event_meta(x)}<p>{e(x.get("description"))}</p>{event_actions(x,base)}<button type="button" class="event-dismiss-popup event-later">Maybe later</button></div></dialog>')
    return ''.join(bars),''.join(dialogs)

def event_page(base):
    upcoming=[]; past=[]
    for x in event_records():
        photo=event_photo(x,base)
        is_past=event_is_past(x)
        card=f'<article class="panel event-list-card" id="event-{e(x["id"])}" {event_attrs(x)} data-event-surface="archive">{photo}<div class="tag event-state">{"Past event" if is_past else "Upcoming"}</div><h3>{e(x["title"])}</h3>{event_meta(x)}<p>{e(x.get("description"))}</p>{event_actions(x,base,False)}</article>'
        (past if is_past else upcoming).append(card)
    return '<section class="section event-directory"><div class="wrap"><div class="section-head"><h2>Upcoming events</h2></div><p class="no-upcoming"'+(' hidden' if upcoming else '')+'>There are no upcoming events announced at present.</p><div class="gridcards event-upcoming-list">'+''.join(upcoming)+'</div><div class="section-head event-archive-heading"><h2>Past events</h2></div><p class="no-past"'+(' hidden' if past else '')+'>No past events to display.</p><div class="gridcards event-past-list">'+''.join(reversed(past))+'</div></div></section>'


def slide_focus(value, default='center'):
    # Only known focal positions reach the generated markup.
    return value if isinstance(value,str) and value in ('center','upper','top','lower','left','right') else default

def homepage_slides(base):
    names={'sky':'Education','swwa':'Women’s empowerment','coat':'Community development'}
    by_code={p['code'].lower():p for p in PROGRAMS}
    result=[]; seen=set()
    for s in (H.get('programme_slides') or [])+[{'programme':code} for code in names]:
        code=s.get('programme')
        if code not in names or code in seen: continue
        seen.add(code); p=by_code[code]; category=names[code]
        result.append(dict(key=code,focus=slide_focus(s.get('image_focus'),'upper' if code in ('sky','coat') else 'center'),label=category,tag=f'{code.upper()} · {category}',heading=s.get('heading') or p['title'],description=s.get('description') or p['summary'],image=slide_image(s,programme_image(p,base)),alt=s.get('alt') or p.get('image_alt') or p['title'],caption=s.get('caption') or f'{code.upper()} · {category}',button=s.get('button_label') or 'Explore '+code.upper(),href=link(code,base)))
    for x in event_records():
        if not x['archived'] and x.get('feature_slider') is True and x['start'] and x['photo']:
            result.append(dict(key='campaign',focus=slide_focus(x.get('image_focus')),label='Featured event',tag='Upcoming event',heading=x['title'],description=x.get('description') or '',image=x['photo'],alt=x.get('image_alt') or x['title'],caption=event_day_label(x),button='Event details',href=event_detail(x,base),start=x['start'],end=x['end'],event_id=x['id']))
    return result
def hero_slider(base):
    slides=homepage_slides(base)
    try: interval=max(10000,min(20000,int(H.get('slider_seconds',12))*1000))
    except (ValueError,TypeError): interval=12000
    messages=[];frames=[];tiles=[]
    for i,s in enumerate(slides):
        active=i==0; campaign=s['key']=='campaign'; eligibility=' hidden' if campaign else ''
        schedule=f' data-start="{s["start"]}" data-end="{s["end"]}" data-campaign-event="{e(s["event_id"])}"' if campaign else ''
        state=f'{" is-active" if active else ""}" aria-hidden="{str(not active).lower()}"'+(' inert' if not active else '')+eligibility
        messages.append(f'<article class="slide-message{state} data-message="{i}" id="slide-message-{i}"><div class="eyebrow">{e(s["tag"])}</div><h2>{e(s["heading"])}</h2><p>{e(s["description"])}</p><div class="actions">{btn(s["button"],s["href"],"primary")}{btn("Support the mission",link("donate",base),"secondary")}</div></article>')
        src=url(s['image'],base)
        image=(f'<img {"src" if active else "data-src"}="{src}" alt="{e(s["alt"])}" {"fetchpriority=high" if active else "fetchpriority=low"} decoding="async">' if src else '')
        frames.append(f'<div class="hero-slide{" is-active" if active else ""}" aria-hidden="{str(not active).lower()}" data-slide="{i}" data-focus="{s["focus"]}"{eligibility}>{image}<div class="hero-caption">{e(s["caption"])}</div></div>')
        tiles.append(f'<button type="button" class="slide-tile" data-go="{i}" aria-controls="slide-message-{i}" aria-current="{str(active).lower()}"{schedule}{eligibility}><span class="slide-number" aria-hidden="true">{i+1:02}</span><span class="slide-tile-label">{e(s["label"])}</span><span class="slide-tile-code">{e(s["key"].upper() if not campaign else "Events")}</span></button>')
    copy='<div class="hero-copy" aria-live="off">' + ''.join(messages) + '</div>'
    photo=f'<div class="hero-photo hero-slider" data-interval="{interval}"><div class="hero-art" aria-hidden="true"><span>Learn.</span><span>Grow.</span><span>Thrive.</span></div><div class="hero-slides">{"".join(frames)}</div></div>'
    controls='<div class="wrap hybrid-controls" hidden><div class="slide-tiles" role="group" aria-label="Choose a programme or campaign">'+''.join(tiles)+'</div><div class="slide-tools"><button type="button" class="slider-arrow" data-prev aria-label="Previous slide">‹</button><span class="slide-position" aria-live="off">1 / 3</span><button type="button" class="slider-arrow" data-next aria-label="Next slide">›</button><button type="button" class="slider-toggle" aria-label="Pause automatic slideshow">Pause</button></div></div>'
    return copy,photo,controls

def section(title,content,extra=''): return f'<section class="section {extra}"><div class="wrap"><div class="section-head"><h2>{e(title)}</h2></div>{content}</div></section>'
def header(title,intro='',label='Pratibha Foundation'): return f'<section class="page-head"><div class="wrap"><div class="eyebrow">{e(label)}</div><h1>{e(title)}</h1><p>{e(intro)}</p></div></section>'
def cards(items): return '<div class="gridcards">'+''.join(items)+'</div>'
def panel(title,body,extra=''): return f'<article class="panel"><h3>{e(title)}</h3><p>{e(body)}</p>{extra}</article>'
def sections(items): return '<section class="section reading-section"><div class="wrap"><div class="reading">'+''.join(f'<div class="reading-block"><h2>{e(x["heading"])}</h2><p>{e(x["body"])}</p></div>' for x in items)+'</div></div></section>'
def programme_image(p,b):
    # A multi-image picker keeps upload available while an image is selected.
    # Publish the first valid selection only; accept legacy string paths too.
    raw=p.get('image') or []
    if isinstance(raw,str): raw=[raw]
    return next((value for value in raw if isinstance(value,str) and url(value,b)),'')

def programme_page(p,b):
    groups=p['sections']
    nav=''.join(f'<li><a href="#programme-section-{i}">{e(g["heading"])}</a></li>' for i,g in enumerate(groups,1))
    image=programme_image(p,b)
    alt=p.get('image_alt') or p['title']
    photo=f'<div class="programme-photo">{pic(image,alt,b)}</div>' if image else ''
    overview=f'<section class="programme-overview"><div class="wrap programme-overview-grid{" has-photo" if photo else ""}"><div><div class="eyebrow">Programme overview</div><h2>About {e(p["code"])}</h2><p>{e(p["overview"])}</p></div>{photo}</div></section>'
    blocks=[]
    for i,g in enumerate(groups,1):
        layout=g.get('layout') or 'list'
        if layout=='cards': layout='activities'  # Backwards-compatible CMS values.
        if layout not in ('list','steps','activities','text'): layout='list'
        tag='ol' if layout in ('steps','activities') else 'ul'
        items=''.join(f'<li class="programme-item"><h3>{e(x["heading"])}</h3><p>{e(x["body"])}</p></li>' for x in (g.get('items') or []))
        items=f'<{tag} class="programme-items {layout}">{items}</{tag}>' if items else ''
        intro=f'<p class="programme-intro">{e(g["body"])}</p>' if g.get('body') else ''
        blocks.append(f'<section class="programme-group" data-presentation="{layout}" id="programme-section-{i}"><div class="programme-group-heading"><h2>{e(g["heading"])}</h2></div>{intro}{items}</section>')
    related=''.join(f'<a href="{link(x["code"].lower(),b)}" class="programme-related"><span class="tag">{e(x["code"])} · {e(x["category"])}</span><strong>{e(x["title"])}</strong><span>Explore programme →</span></a>' for x in PROGRAMS if x["code"]!=p["code"])
    return header(p['title'],p['summary'],p['code']+' · '+p['category'])+overview+f'<div class="wrap programme-layout"><nav class="programme-nav" aria-label="On this page"><strong>On this page</strong><ul>{nav}</ul></nav><div class="programme-main">{"".join(blocks)}</div></div><section class="programme-cta"><div class="wrap programme-cta-inner"><div><h2>Support {e(p["code"])}</h2><p>Help us continue this work through your time or contribution.</p></div><div class="actions">{btn("Donate",link("donate",b),"primary")}{btn("Volunteer",link("volunteer",b),"secondary")}</div></div></section>'+section('Explore our other programmes','<div class="programme-related-grid">'+related+'</div>','programme-more')

def program_cards(b):
    return '<div class="programs">'+''.join(f'<article class="program"><div class="program-image"><span class="program-letter" aria-hidden="true">{e(p["code"])}</span>{pic(programme_image(p,b),p.get("image_alt") or p["title"],b)}</div><div class="program-body"><span class="tag">{e(p["code"])} · {e(p["category"])}</span><h3>{e(p["title"])}</h3><p>{e(p["summary"])}</p><a class="more" href="{link(p["code"].lower(),b)}">Explore {e(p["code"])} →</a></div></article>' for p in PROGRAMS)+'</div>'
def impact_section(b):
    if not S.get('impact'): return ''
    items=[]
    for x in S['impact']:
        if not isinstance(x,dict): continue
        value=str(x.get('value') if x.get('value') is not None else '').strip()
        label=str(x.get('label') or '').strip()
        if not value or not label: continue
        match=re.fullmatch(r'([0-9][0-9,]{0,14})(\+?)',value)
        attrs=f' data-count="{int(match.group(1).replace(",",""))}" data-suffix="{e(match.group(2))}"' if match else ''
        items.append(f'<div class="impact-stat"><div class="impact-value" aria-hidden="true"{attrs}>{e(value)}</div><span class="sr-only">{e(value)}</span><div class="impact-label">{e(label)}</div></div>')
    if not items: return ''
    return '<section class="section impact-section" aria-labelledby="impact-heading"><div class="wrap"><div class="impact-heading"><div><div class="eyebrow">Our reach</div><h2 id="impact-heading">The impact we make together</h2></div><p>Our grassroots programmes work towards a society where every child can access education.</p></div><div class="impact-grid">'+''.join(items)+'</div><div class="impact-footer"><small>Figures reported by the foundation.</small>'+btn('Support our work',link('donate',b),'primary')+'</div></div></section>'
def supporter_section(b,show_cta=True):
    if not S.get('supporters'): return ''
    items=[]
    for x in S['supporters']:
        image=pic(x.get('image'),x['name']+' logo',b)
        items.append(f'<li class="supporter-tile">{image}<span class="supporter-name">{e(x["name"])}</span></li>')
    return section('Meet our supporters','<p class="section-intro">Together with the organisations that support our work, we can reach more communities.</p><ul class="supporter-grid" aria-label="Foundation supporters">'+''.join(items)+'</ul>'+('<div class="section-end">'+btn('Partner with us',link('partnerships',b),'secondary')+'</div>' if show_cta else ''),'supporter-section')
def donate(b): return btn('Donate now',url(S.get('donation_url'),b)) or btn('Contact us to donate',link('contact',b))
FORM_SPECS=json.loads((ROOT/'scripts/website-form-fields.json').read_text(encoding='utf-8'))
def website_endpoint():
    value=str(S.get('website_form_endpoint') or '').strip()
    try:
        parsed=urlsplit(value)
        if parsed.scheme=='https' and parsed.netloc=='script.google.com' and re.fullmatch(r'/macros/s/[A-Za-z0-9_-]+/exec',parsed.path) and not parsed.query and not parsed.fragment: return value
    except ValueError: pass
    return ''

def form_cta(kind,b):
    spec=FORM_SPECS[kind]; endpoint=website_endpoint()
    # Preserve field order and backend schema; use full rows for otherwise
    # unpaired fields before a full-width textarea or at the end of a grid.
    wide_fields={
        'volunteer':{'full_name','organisation'},
        'internship-program':{'full_name','start_date'},
        'contact':{'phone'},
        'partnerships':set(),
    }[kind]
    fields=[]
    for key,label,typ,required,limit in spec['fields']:
        ident='website-'+key
        req=' required' if required else ''
        mark=' <span aria-hidden="true">*</span>' if required else ''
        if typ=='days':
            choices=''.join(f'<label class="website-day"><input type="checkbox" name="{key}" value="{day}"> {day}</label>' for day in ('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'))
            fields.append(f'<fieldset class="website-days form-wide"><legend>{e(label)}{mark}</legend><div class="website-day-grid">{choices}</div><p class="field-help">Choose at least one day.</p></fieldset>')
            continue
        if typ=='select':
            options=''.join(f'<option value="{e(choice)}">{e(choice)}</option>' for choice in spec['choices'][key])
            field=f'<select id="{ident}" name="{key}"{req}><option value="">Select partnership type</option>{options}</select>'
        elif typ=='textarea':
            field=f'<textarea id="{ident}" name="{key}" rows="4" maxlength="{limit}"{req}></textarea>'
        else:
            autocomplete={'full_name':'name','phone':'tel','email':'email','organisation':'organization','designation':'organization-title','start_date':'off'}.get(key,'off')
            field=f'<input id="{ident}" name="{key}" type="{typ}" autocomplete="{autocomplete}"'+(f' maxlength="{limit}"' if typ!='date' else '')+(' minlength="7"' if typ=='tel' else '')+req+'>'
        fields.append(f'<div class="website-field{" form-wide" if typ=="textarea" or key in wide_fields else ""}"><label for="{ident}">{e(label)}{mark}</label>{field}</div>')
    submit_label=spec.get('submit_label','Send enquiry' if kind=='contact' else 'Submit application')
    action=f' action="{e(endpoint)}"' if endpoint else ''
    availability='Complete the details below. Required fields are marked *.' if endpoint else 'Online submissions are not yet enabled. For assistance, use the contact details on our Contact Us page.'
    return f'<div class="form-entry website-form-entry" data-form-state="{"configured" if endpoint else "unconfigured"}"><h3>{e(spec["title"])}</h3><p>{e(availability)}</p><form class="website-form" method="post" target="website-response-frame" data-kind="{e(kind)}"{action}><input type="hidden" name="form_kind" value="{e(kind)}"><input type="hidden" name="request_id" value=""><input type="hidden" name="reply_origin" value=""><div class="website-trap" aria-hidden="true"><label>Leave blank<input name="company_website" tabindex="-1" autocomplete="off"></label></div><div class="website-fields">{"".join(fields)}</div><label class="website-consent"><input type="checkbox" name="consent" value="yes" required><span>I agree that Pratibha Foundation may use these details to respond to my enquiry or application. Do not include identity documents, bank information or medical records.</span></label><div class="actions"><button class="btn solid website-submit" type="submit" disabled>{e(submit_label)}</button></div><p class="website-form-status" role="status" aria-live="polite"></p><noscript><p>Enable JavaScript to submit, or use our Contact Us page.</p></noscript></form><iframe name="website-response-frame" title="Form submission response" hidden></iframe></div>'

def theme_switcher(base):
    choices=''.join(f'<button type="button" data-theme-choice="{k}" aria-pressed="{str(k==THEME).lower()}">{e(label)}</button>' for k,label in THEMES.items())
    return f'<aside class="theme-preview" aria-label="Design preview"><div class="wrap theme-preview-inner"><div><strong>Design preview</strong><small>Compare three different page layouts. Your choice is for this session only.</small></div><div class="theme-choices">{choices}<button type="button" data-theme-reset>Reset</button></div></div></aside>'
def render(slug,title,description,body):
    b='../' if slug else './'; name=e(S['name']); email=e(S['email']); phone=e(S['phone']); tel=re.sub(r'[^+0-9]','',S['phone']); nav=''.join(f'<a href="{link(p,b)}"'+(' aria-current="page"' if slug==p else '')+f'>{e(t)}</a>' for p,t in NAV)
    foot=lambda items:''.join(f'<a href="{link(p,b)}">{e(t)}</a>' for p,t in items)
    social=social_icons(b,'footer'); header_social=social_icons(b,'header')
    policies=''.join(f'<a href="{url(S.get(k),b)}">{t}</a>' for k,t in [('privacy_url','Privacy policy'),('terms_url','Terms of use'),('refund_url','Refund policy')] if url(S.get(k),b))
    event_bars,event_dialogs=event_promotions(b)
    doc=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} | {name}</title><meta name="description" content="{e(description)}"><meta name="theme-color" content="#172d45"><link rel="stylesheet" href="{b}assets/site.css?v={REV}"><link rel="stylesheet" href="{b}assets/themes.css?v={REV}"><link rel="stylesheet" href="{b}assets/editorial.css?v={REV}"><link rel="stylesheet" href="{b}assets/carousel.css?v={REV}"><link rel="stylesheet" href="{b}assets/events.css?v={REV}"><link rel="stylesheet" href="{b}assets/forms.css?v={REV}"><link rel="stylesheet" href="{b}assets/spacing.css?v={REV}"><link rel="stylesheet" href="{b}assets/master.css?v={REV}"><script defer src="{b}assets/site.js?v={REV}"></script><script defer src="{b}assets/forms.js?v={REV}"></script><meta name="robots" content="noindex,nofollow"></head><body data-theme="{THEME}"><a class="skip" href="#main">Skip to content</a>{event_bars}<div class="top"><div class="wrap"><span>Rooted in communities · Vadodara, Gujarat</span><div class="top-contact"><a href="tel:{tel}">{phone}</a>{header_social}</div></div></div><header><div class="wrap nav"><a class="brand" href="{b}">{pic(S.get('logo'),'Pratibha Foundation',b,eager=True)}<span class="brand-fallback"><span class="brand-mark" aria-hidden="true">P</span><span>Pratibha<small>FOUNDATION</small></span></span></a><button class="menu" aria-expanded="false" aria-controls="navigation">Menu</button><nav class="navlinks" id="navigation" aria-label="Main navigation">{nav}</nav><a class="btn primary header-donate" href="{url(S.get('donation_url'),b) or link('donate',b)}">Donate now</a></div></header><main id="main">{body}</main><footer><div class="footer-action"><div class="wrap footer-action-inner"><h2>We can’t help everyone, but everyone can help someone</h2><div class="actions">{donate(b)}{btn('Become a volunteer',link('volunteer',b),'secondary')}</div></div></div><div class="wrap"><div class="footer-grid"><div><div class="footer-title">{name}</div><p>Opportunity, equality and dignity for children and communities.</p></div><div><h3>Discover</h3><div class="links">{foot([('about','About us'),('team','Our team'),('project','Programmes'),('gallery','Gallery'),('events','Events')])}</div></div><div><h3>Get involved</h3><div class="links">{foot([('volunteer','Volunteer'),('internship-program','Internships'),('partnerships','Partnerships'),('donate','Donate')])}</div>{social}</div><div><h3>Contact</h3><address>{e(S['address'])}</address><div class="links"><a href="tel:{tel}">{phone}</a><a href="mailto:{email}">{email}</a></div></div><div class="bottom"><span>© {date.today().year} {name} · Review preview</span><div>{policies} <a href="{link('admin',b)}">Content editor</a></div></div></div></footer>{event_dialogs}</body></html>'''
    dest=OUT/slug/'index.html';dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(doc,encoding='utf-8')
    index.append(dict(path=slug,title=title,description=description))
if OUT.exists(): shutil.rmtree(OUT)
OUT.mkdir();shutil.copytree(ROOT/'assets',OUT/'assets');shutil.copytree(ROOT/'uploads',OUT/'uploads');(OUT/'.nojekyll').touch();index=[]
b='./'; slide_copy,slide_photo,slide_controls=hero_slider(b)
home=f'''<section class="hero hybrid-hero" role="region" aria-label="Foundation programmes and campaigns" aria-roledescription="carousel"><div class="wrap"><h1 class="hero-site-heading">{e(H['headline'])} {e(H['highlight'])}</h1></div><div class="wrap hero-grid">{slide_copy}{slide_photo}<aside class="hero-quicklinks" aria-label="Ways to get involved"><span class="tag">Make a difference</span><h2>Find your way to help.</h2><a href="{link('volunteer',b)}"><span>Volunteer<small>Give your time and skills</small></span><span aria-hidden="true">→</span></a><a href="{link('internship-program',b)}"><span>Internships<small>Learn through community work</small></span><span aria-hidden="true">→</span></a><a href="{link('donate',b)}"><span>Donate<small>Support our programmes</small></span><span aria-hidden="true">→</span></a></aside></div>{slide_controls}</section><div class="strip"><div class="wrap home-purpose"><div class="eyebrow">{e(H['eyebrow'])}</div><p>{e(H['intro'])}</p></div><div class="wrap">'''+''.join(f'<div class="strip-item"><div class="strip-icon" aria-hidden="true">{i:02}</div><div><strong>{t}</strong><small>{d}</small></div></div>' for i,t,d in [(1,'Educate children','Make learning accessible'),(2,'Empower women','Build skills and independence'),(3,'Strengthen communities','Create lasting local change')])+'</div></div>'
home=home.replace('</section><div class="strip">','</section>'+event_home(b)+'<div class="strip">',1)
home+=impact_section(b)
home+=section('Three programmes. One purpose.', '<p class="section-intro">Practical, community-led action for education, women’s empowerment and child rights.</p>'+program_cards(b),'programme-section')
home+=f'<section class="section mission"><div class="wrap mission-grid"><div class="mission-image">{pic(H["mission_image"],H["mission_alt"],b)}</div><div><div class="eyebrow">Who we are</div><h2>{e(H["mission_title"])}</h2><p>{e(H["mission_text"])}</p>{btn("Get to know us",link("about",b),"solid")}</div></div></section>'
home+=section('Small steps. Real change.',cards([panel(x['title'],x['summary'],f'<a class="more" href="{link(x["link"],b)}">Explore {e(x["programme"])} →</a>') for x in C['stories']['stories']])+f'<div class="section-end">{btn("Read our stories",link("stories",b),"secondary")}</div>','stories-section')
home+=supporter_section(b)
home+='<section class="section join"><div class="wrap"><div class="section-head"><div><div class="eyebrow">Your time. Your talent. Your support.</div><h2>Change starts with us.</h2></div><p>There is more than one way to make a difference.</p></div><div class="join-grid">'+''.join(f'<article class="join-card"><h3>{t}</h3><p>{d}</p><a href="{link(p,b)}">Get involved →</a></article>' for p,t,d in [('volunteer','Volunteer','Share your time and skills.'),('internship-program','Internship','Learn through practical experience.'),('partnerships','Partner with us','Support lasting grassroots initiatives.')])+'</div></div></section>'
render('','Home',H['intro'],'<div class="home-content">'+home+'</div>')
b='../'
render('project','Our programmes','Education, empowerment and community development.',header('Our programmes','We work with local leaders, government bodies and residents to identify needs and develop sustainable solutions in education, women’s empowerment and community infrastructure.')+section('Explore our work',program_cards(b)))
for slug,p in zip(('sky','swwa','coat'),PROGRAMS): render(slug,p['title'],p['summary'],programme_page(p,b))
for slug in ['about','volunteer','internship-program']:
    p=C[slug]; body=header(p['title'],p['intro'])+sections(p['sections']); body+=section('Meet the people behind our work',btn('Our team',link('team',b),'solid'),'inner-cta') if slug=='about' else section('Join us today',form_cta(slug,b),'form-section');render(slug,p['title'],p['intro'],body+(supporter_section(b) if slug=='about' else ''))
p=C['team'];members=[]
for x in p['members']:
    photo=pic(x.get('image'),x['name'],b,'team-photo')
    testimony=str(x.get('testimony') or '').strip()
    quote=f'<blockquote class="team-testimony"><span class="team-testimony-label">In their words</span><p>{e(testimony)}</p></blockquote>' if testimony else ''
    members.append(f'<article class="panel team-member{" has-photo" if photo else ""}">{photo}<div class="team-member-copy"><h3>{e(x["name"])}</h3><p>{e(x["role"])}</p>{quote}</div></article>')
render('team',p['title'],p['intro'],header(p['title'],p['intro'])+section('Team Pratibha','<div class="team-grid">'+''.join(members)+'</div>','team-section'))
p=C['gallery']; albums=[]
for a in p['albums']:
    overrides={x['image']:x['alt'] for x in (a.get('descriptions') or []) if x.get('image') and x.get('alt')}
    images=list(dict.fromkeys(x for x in (a.get('images') or []) if isinstance(x,str) and url(x,b)))
    prefix=a.get('alt_prefix') or a['title']
    entries=[(image,overrides.get(image) or f'{prefix} — photo {i}') for i,image in enumerate(images,1)]
    photos=''.join(f'<a class="photo-link" href="{url(image,b)}" aria-label="View photo: {e(alt)}">{pic(image,alt,b)}</a>' for image,alt in entries)
    cover=pic(entries[0][0],entries[0][1],b,'album-cover') if entries else ''
    details=f'<details class="album-details"><summary>View {len(entries)} {"photo" if len(entries)==1 else "photos"}</summary><div class="album-photos">{photos}</div></details>' if entries else '<p>No photographs added yet.</p>'
    albums.append(f'<article class="panel" data-filter="{e(a["title"].lower())}">{cover}<h3>{e(a["title"])}</h3>{details}</article>')
render('gallery',p['title'],p['intro'],header(p['title'],p['intro'])+section('Photo albums','<div class="searchbox"><label for="gallery-filter">Find an album</label><input id="gallery-filter" type="search" placeholder="Search by activity"></div><p id="gallery-count" aria-live="polite"></p><div class="gallery">'+cards(albums)+'</div><dialog class="gallery-dialog"><button class="btn secondary" type="button">Close image</button><img alt=""></dialog>'))
p=C['events'];render('events',p['title'],p['intro'],header(p['title'],p['intro'])+event_page(b))
p=C['stories'];render('stories',p['title'],p['intro'],header(p['title'],p['intro'])+section('Our work in action',cards([panel(x['title'],x['summary'],btn('Explore programme',link(x['link'],b),'secondary')) for x in p['stories']])))
tel=re.sub(r'[^+0-9]','',S['phone'])
render('contact','Contact us','We would love to hear from you.',header('Contact us','Questions, ideas or ways to get involved?')+section('Reach our team','<div class="contact-grid">'+panel('Visit our office',S['address'])+panel('Call or email',S['hours'],f'<p><a href="tel:{tel}">{e(S["phone"])}</a></p><p><a href="mailto:{e(S["email"])}">{e(S["email"])}</a></p>')+'</div>','contact-details-section')+section('Get in touch',form_cta('contact',b),'form-section'))
render('partnerships','Partner with us','Support community initiatives.',header('Partner with us','Together, we can create lasting opportunities for children, women and communities.')+section('Ways to partner',cards([panel('Corporate CSR & programme sponsorship','Explore support for education, women’s empowerment and community development initiatives.'),panel('Employee volunteering & institutional collaboration','Share professional skills, time and knowledge with our programmes.'),panel('In-kind support','Discuss resources, materials or other practical support that meets community needs.')]))+section('Start a conversation',form_cta('partnerships',b),'form-section')+supporter_section(b,show_cta=False))
render('donate','Support our work','Help create opportunities for children and communities.',header('Support our work','Your contribution can help the foundation continue its programmes.')+section('Make a donation','<div class="donation-panel"><div class="donation-copy"><h3>Support programmes that make a difference</h3><p>Help the foundation continue its work in education, women’s empowerment and community development.</p><p class="donation-note">You will be taken to the foundation’s external payment page. Confirm recipient details before paying.</p></div><div class="actions">'+donate(b)+btn('Ask a question',link('contact',b),'secondary')+'</div></div>','donation-section'))
render('admin','Content manager','Manage website content in Pages CMS.',header('Content manager','For authorised foundation staff only. Sign in through GitHub to make changes.')+section('Manage website content','<p class="section-intro">Use the secure Pages CMS editor. Your changes are stored in the repository and published only after automated tests pass.</p>'+btn('Sign in to Pages CMS','https://app.pagescms.org/','solid')+btn('Open website editor','https://app.pagescms.org/github/pratibhafoundation/pratibhafoundation.github.io/main/file/home','secondary')+'<div class="admin-modules">'+cards([panel('Team members & photos','Add, edit or reorder team members. Upload a profile photograph or leave it blank.'),panel('Media library','Upload approved images and organise them into folders. Select existing photos when editing content.'),panel('Homepage & slideshow','Change headlines, images, captions and the slideshow interval.'),panel('Gallery & programmes','Upload or select multiple photographs in each album, and edit programme descriptions.'),panel('Website settings','Manage impact figures, supporter logos, contact information and payment links.'),panel('Events & stories','Create or update events and success stories.')])+'</div>','admin-section')+section('First-time setup','<ol class="admin-steps"><li>Sign in to Pages CMS using GitHub.</li><li>Authorise its GitHub App for pratibhafoundation/pratibhafoundation.github.io only.</li><li>Select the repository and main branch.</li><li>Open Team members &amp; photos, expand a member, select or upload a photograph, then save.</li><li>Check the deployment before reviewing the public page.</li></ol><div class="actions">'+btn('View deployment status','https://github.com/pratibhafoundation/pratibhafoundation.github.io/actions','secondary')+btn('Media management guide','https://pagescms.org/docs/guides/media/','secondary')+'</div><p class="admin-note">Only publish images approved for public use. Never upload confidential files or applicant information. Access is controlled by Pages CMS and GitHub, not by this informational landing page.</p>','admin-setup'))
render('search','Search','Find pages and programmes.',header('Search','Find information across the website.')+section('Search the site','<div class="searchbox"><label for="site-search">Search</label><input id="site-search" type="search" placeholder="Education, volunteering, events…"></div><p id="search-status" aria-live="polite"></p><div id="results" class="gridcards"></div>'))
(OUT/'search-index.json').write_text(json.dumps(index,ensure_ascii=False),encoding='utf-8');(OUT/'robots.txt').write_text('User-agent: *\nDisallow: /admin/\n')
print(f'Built {len(index)} pages to {OUT}')
