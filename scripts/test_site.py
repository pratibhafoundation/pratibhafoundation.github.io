from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import json
R=Path(__file__).resolve().parents[1];D=R/'dist'
class Parser(HTMLParser):
 def __init__(self):super().__init__();self.links=[];self.ids=set();self.duplicates=[];self.titles=0;self.h1=0;self.alt_errors=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='title':self.titles+=1
  if tag=='h1':self.h1+=1
  if 'id' in a:
   if a['id'] in self.ids:self.duplicates.append(a['id'])
   self.ids.add(a['id'])
  if tag=='img' and 'alt' not in a:self.alt_errors.append(a.get('src'))
  for k in ('href','src','data-src','data-event-src'):
   if k in a:self.links.append(a[k])
errors=[];pages=list(D.rglob('index.html'))
for p in pages:
 parser=Parser();parser.feed(p.read_text(encoding='utf-8'));assert parser.titles==1 and parser.h1==1,(p,parser.titles,parser.h1);assert not parser.duplicates and not parser.alt_errors
 for href in parser.links:
  u=urlsplit(href)
  if u.scheme or u.netloc:continue
  target=(p.parent/unquote(u.path)).resolve() if u.path else p
  if target.is_dir():target=target/'index.html'
  if not target.exists():errors.append(f'{p.relative_to(D)}: {href}')
assert not errors,errors
config=json.loads((R/'.pages.yml').read_text());assert all((R/x['path']).is_file() for x in config['content']);assert len(pages)==17
print(f'PASS: {len(pages)} pages; internal links/assets, headings, IDs, alt attributes, CMS content files')


home=json.loads((R/'content/home.json').read_text());page=(D/'index.html').read_text()
assert 'class="hero-photo hero-slider"' in page
try: expected=max(10000,min(20000,int(home.get('slider_seconds',12))*1000))
except (TypeError,ValueError): expected=12000
assert f'data-interval="{expected}"' in page
n=page.count('data-slide="')
assert n>=3
assert 'aria-label="Previous slide"' in page and 'aria-label="Next slide"' in page and 'Pause automatic slideshow' in page
assert page.count('data-message="')==n and page.count('class="slide-tile"')==n
assert page.count('class="slide-message is-active"')==1
assert page.count('fetchpriority=high')>=1 and page.count('data-src="')<=n-1
assert 'class="hero-site-heading"' in page and 'class="hybrid-hero"' not in page # combined class is hero hybrid-hero
assert page.count('hero-slide is-active')==min(1,n)
assert page.count('data-focus="')==n
import re
assert set(re.findall(r'data-focus="([^"]+)"',page))<= {'center','upper','top','lower','left','right'}
for collection,field_name in [('home','programme_slides'),('events','events')]:
    fields=next(f for f in next(x for x in config['content'] if x['name']==collection)['fields'] if f['name']==field_name)['fields']
    focus=next(f for f in fields if f['name']=='image_focus')
    assert {v['value'] for v in focus['options']['values']}=={'center','upper','top','lower','left','right'}

settings=json.loads((R/'content/settings.json').read_text())
assert settings.get('theme','roots') in ('roots','hope','editorial','master')
assert 'assets/themes.css?' in page and 'class="theme-preview"' not in page
assert f'data-theme="{settings.get("theme","editorial")}"' in page
assert (D/'uploads/slider-test-education.svg').is_file()
config=json.loads((R/'.pages.yml').read_text())
library=next(x for x in config['media'] if x['name']=='images')
assert library['input']=='uploads' and library['output']=='/uploads'
for slug in ('sky','swwa','coat'):
    programme=next(x for x in config['content'] if x['name']==slug)
    photo=next(f for f in programme['fields'] if f['name']=='image')
    assert photo['type']=='image' and photo['options']['media']=='images'
    assert photo['options']['multiple'] is True and photo['options']['unique'] is True and photo['options']['path']=='uploads'
for item in config['content']:
    data=json.loads((R/item['path']).read_text())
    # Pages CMS may omit optional fields when their value is blank.
    allowed={f['name'] for f in item['fields']}
    required={f['name'] for f in item['fields'] if f.get('required') is True}
    assert required<=set(data)<=allowed,(item['path'],required-set(data),set(data)-allowed)
print('PASS: slideshow markup, local test media, themes and CMS field coverage')

for slug,headings in {'sky':['LEAF','STEM','CTC','TAPE','Teacher training','Why SKY matters'],'swwa':['AAA','skill-based training','awareness','Why SWWA matters'],'coat':['governance','rights and responsibilities','health and wellness','public safety','equality','disaster management']}.items():
    groups=json.loads((R/f'content/{slug}.json').read_text())['sections']
    actual=' '.join([g['heading']+' '+(g.get('body') or '')+' '+' '.join(i['heading']+' '+i['body'] for i in (g.get('items') or [])) for g in groups]).lower()
    assert all(x.lower() in actual for x in headings),(slug,actual)
print('PASS: programme topic coverage')

# Team photos are optional and adding a CMS image must render only the intended member.
import tempfile, shutil, subprocess, sys
team=json.loads((R/'content/team.json').read_text())
team_config=next(x for x in config['content'] if x['name']=='team')
image_field=next(x for x in next(f for f in team_config['fields'] if f['name']=='members')['fields'] if x['name']=='image')
assert image_field['type']=='image' and image_field.get('required') is False
assert any(x['name']=='testimony' and x['type']=='text' and x.get('required') is False for x in next(f for f in team_config['fields'] if f['name']=='members')['fields'])
team_page=(D/'team/index.html').read_text()
assert team_page.count('class="team-photo"')==sum(bool(m.get('image')) for m in team['members'])
assert 'class=placeholder' not in team_page
assert team_page.count('class="team-testimony"')==sum(bool(str(m.get('testimony') or '').strip()) for m in team['members'])
with tempfile.TemporaryDirectory() as folder:
    temp=Path(folder)
    for name in ('content','assets','scripts'):
        shutil.copytree(R/name,temp/name)
    (temp/'uploads').mkdir()
    shutil.copy2(R/'uploads/slider-test-education.svg',temp/'uploads/slider-test-education.svg')
    fixture=json.loads((temp/'content/team.json').read_text())
    for m in fixture['members']: m.pop('image',None)
    fixture['members'][0]['image']='/uploads/slider-test-education.svg'
    for m in fixture['members']: m['testimony']=''
    fixture['members'][0]['testimony']='Test statement <safe> & approved.'
    fixture['members'][1]['testimony']='Test statement without portrait.'
    (temp/'content/team.json').write_text(json.dumps(fixture),encoding='utf-8')
    subprocess.run([sys.executable,str(temp/'scripts/build.py')],check=True,capture_output=True)
    sample=(temp/'dist/team/index.html').read_text()
    assert sample.count('class="team-photo"')==1
    assert 'src="../uploads/slider-test-education.svg"' in sample
    assert 'class=placeholder' not in sample
    assert sample.count('class="team-testimony"')==2
    assert 'Test statement &lt;safe&gt; &amp; approved.' in sample
    assert 'Test statement without portrait.' in sample
print('PASS: optional team portraits, CMS upload path, and names-only directory')

for slug,expected_counts in {'sky':[3,4,2,0],'swwa':[3,3,3,0],'coat':[3,3,6,0]}.items():
    data=json.loads((R/f'content/{slug}.json').read_text())
    assert [len(g.get('items') or []) for g in data['sections']]==expected_counts
    html=(D/slug/'index.html').read_text()
    assert 'class="programme-overview"' in html and 'class="programme-nav"' in html
    assert html.count('class="programme-item"')==sum(expected_counts)
    for i,g in enumerate(data['sections'],1):
        assert f'href="#programme-section-{i}"' in html and f'id="programme-section-{i}"' in html
    assert 'class="programme-cta"' in html
print('PASS: structured programme layouts, content counts, in-page navigation and calls to action')

# Pages CMS serializes blank optional fields by omitting keys. Reproduce the
# actual SKY image-only save shape and confirm rendering remains identical.
from copy import deepcopy
def cms_optional_section_fixture(data):
    data=deepcopy(data)
    for group in data['sections']:
        if not group.get('items'):
            group.pop('items',None)
        if not group.get('body'):
            group.pop('body',None)
    return data

with tempfile.TemporaryDirectory() as folder:
    temp=Path(folder)
    for name in ('content','assets','scripts'):
        shutil.copytree(R/name,temp/name)
    (temp/'uploads').mkdir()
    for slug,counts in {'sky':[3,4,2,0],'swwa':[3,3,3,0],'coat':[3,3,6,0]}.items():
        path=temp/f'content/{slug}.json'
        data=cms_optional_section_fixture(json.loads(path.read_text()))
        assert 'items' not in data['sections'][-1]
        assert [len(g.get('items') or []) for g in data['sections']]==counts
        # Also cover an omitted optional introduction without changing required item text.
        data['sections'][0].pop('body',None)
        path.write_text(json.dumps(data),encoding='utf-8')
    subprocess.run([sys.executable,str(temp/'scripts/build.py')],check=True,capture_output=True)
    for slug,expected in {'sky':9,'swwa':9,'coat':12}.items():
        html=(temp/'dist'/slug/'index.html').read_text()
        assert html.count('class="programme-item"')==expected,(slug,expected)
        assert html.count('class="programme-group"')==4
        assert 'id="programme-section-4"' in html
        assert 'class="programme-cta"' in html
print('PASS: CMS omitted empty nested items and optional introductions')


# Content hierarchy: activities and models are one ordered list under a main heading.
for slug,title,count in [('coat','Our activity areas',6),('sky','Our learning models',4),('swwa','Three core activities',3)]:
    data=json.loads((R/f'content/{slug}.json').read_text())
    group=next(g for g in data['sections'] if g['heading']==title)
    assert group['layout']=='activities' and len(group.get('items') or [])==count
    assert all('activity areas —' not in x['heading'].lower() for x in (group.get('items') or []))
    html=(D/slug/'index.html').read_text()
    assert html.count('<h2>'+title+'</h2>')==1
    assert '<ol class="programme-items activities">' in html
    assert 'class="programme-index"' not in html
print('PASS: source-led programme hierarchy')

# Gallery album images are a native multi-image field, not nested upload-per-photo objects.
gallery=json.loads((R/'content/gallery.json').read_text())
gallery_config=next(x for x in config['content'] if x['name']=='gallery')
album_fields=next(f for f in gallery_config['fields'] if f['name']=='albums')['fields']
image_field=next(f for f in album_fields if f['name']=='images')
assert image_field['type']=='image' and image_field['options']['multiple'] is True
assert image_field['options']['unique'] is True
gallery_html=(D/'gallery/index.html').read_text()
assert gallery_html.count('class="photo-link"')==sum(len(set(a.get('images') or [])) for a in gallery['albums'])
assert gallery_html.count('class="album-cover"')==sum(bool(a.get('images')) for a in gallery['albums'])
for a in gallery['albums']:
    assert all(isinstance(x,str) for x in (a.get('images') or []))
    assert 'photos' not in a
print('PASS: bulk gallery field and published photograph counts')
with tempfile.TemporaryDirectory() as folder:
    temp=Path(folder)
    for name in ('content','assets','scripts'):
        shutil.copytree(R/name,temp/name)
    (temp/'uploads').mkdir()
    for name in ('slider-test-education.svg','slider-test-empowerment.svg'):
        shutil.copy2(R/'uploads'/name,temp/'uploads'/name)
    g=json.loads((temp/'content/gallery.json').read_text())
    g['albums']=[{'title':'Bulk upload test','images':['/uploads/slider-test-education.svg','/uploads/slider-test-empowerment.svg'],'descriptions':[{'image':'/uploads/slider-test-education.svg','alt':'Custom accessible description'}]},{'title':'Empty album'}]
    (temp/'content/gallery.json').write_text(json.dumps(g),encoding='utf-8')
    subprocess.run([sys.executable,str(temp/'scripts/build.py')],check=True,capture_output=True)
    html=(temp/'dist/gallery/index.html').read_text()
    assert html.count('class="photo-link"')==2
    assert 'View 2 photos' in html and 'Custom accessible description' in html
    assert 'Bulk upload test — photo 2' in html and 'No photographs added yet.' in html
    assert '../uploads/slider-test-education.svg' in html and '../uploads/slider-test-empowerment.svg' in html
print('PASS: bulk additions, custom and default alt descriptions, empty albums')

# Programme image replacement: native multi-picker, single published photograph.
for slug in ('sky','swwa','coat'):
    data=json.loads((R/f'content/{slug}.json').read_text())
    selected=data.get('image') or []
    assert isinstance(selected,list)
    html=(D/slug/'index.html').read_text()
    assert html.count('class="programme-photo"')==int(bool(selected))
    if selected:
        assert f'src="..{selected[0]}"' in html if selected[0].startswith('/uploads/') else selected[0] in html
with tempfile.TemporaryDirectory() as folder:
    temp=Path(folder)
    for name in ('content','assets','scripts'):
        shutil.copytree(R/name,temp/name)
    (temp/'uploads').mkdir()
    first='/uploads/slider-test-education.svg'
    second='/uploads/slider-test-empowerment.svg'
    for image in (first,second):
        shutil.copy2(R/image.lstrip('/'),temp/image.lstrip('/'))
    def save_programme(slug,selection):
        path=temp/f'content/{slug}.json'
        data=json.loads(path.read_text())
        data['image']=selection
        path.write_text(json.dumps(data),encoding='utf-8')
    save_programme('sky',[first,second])
    save_programme('swwa',[second])
    save_programme('coat',[])
    subprocess.run([sys.executable,str(temp/'scripts/build.py')],check=True,capture_output=True)
    sky=(temp/'dist/sky/index.html').read_text()
    swwa=(temp/'dist/swwa/index.html').read_text()
    coat=(temp/'dist/coat/index.html').read_text()
    assert sky.count('class="programme-photo"')==1 and 'src="..'+first+'"' in sky and 'src="..'+second+'"' not in sky
    assert swwa.count('class="programme-photo"')==1 and 'src="..'+second+'"' in swwa
    assert 'class="programme-photo"' not in coat and 'programme-overview-grid has-photo' not in coat
    projects=(temp/'dist/project/index.html').read_text()
    assert 'src="..'+first+'"' in projects and 'src="..'+second+'"' in projects
    save_programme('sky',[second,first])
    subprocess.run([sys.executable,str(temp/'scripts/build.py')],check=True,capture_output=True)
    sky=(temp/'dist/sky/index.html').read_text()
    assert 'src="..'+second+'"' in sky and 'src="..'+first+'"' not in sky
print('PASS: programme image picker preserves current photo, supports replacement, reorder and empty selection')

# Global donation access must survive responsive navigation refactors.
from html import escape
payment=settings.get('donation_url')
for p in pages:
    markup=p.read_text(encoding='utf-8')
    expected=escape(payment,quote=True) if payment else ('../donate/' if p.parent!=D else './donate/')
    assert markup.count('class="btn primary header-donate"')==1,p
    assert f'class="btn primary header-donate" href="{expected}">Donate now</a>' in markup,p
    assert markup.index('</nav><a class="btn primary header-donate"')<markup.index('</header>'),p
    assert 'class="footer-action"' in markup,p
    assert 'Become a volunteer' in markup,p
print('PASS: global Donate now and volunteer footer actions on all 17 pages')


# Native themed forms exist independently of the old host and remain disabled until configured.
from html.parser import HTMLParser
import re
schema=json.loads((R/'scripts/website-form-fields.json').read_text())
class NativeForm(HTMLParser):
    def __init__(self):super().__init__();self.form=None;self.names=set();self.button=None;self.in_select=None;self.options={}
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='form' and a.get('class')=='website-form':self.form=a
        if tag in ('input','textarea','select') and 'name' in a:self.names.add(a['name'])
        if tag=='select' and 'name' in a:self.in_select=a['name'];self.options[self.in_select]=[]
        if tag=='option' and self.in_select and a.get('value'):self.options[self.in_select].append(a['value'])
        if tag=='button' and 'website-submit' in a.get('class',''):self.button=a
    def handle_endtag(self,tag):
        if tag=='select':self.in_select=None
configured=str(settings.get('website_form_endpoint') or '').strip()
configured=bool(re.fullmatch(r'https://script\.google\.com/macros/s/[A-Za-z0-9_-]+/exec',configured))
for slug,spec in schema.items():
    html=(D/slug/'index.html').read_text()
    parser=NativeForm();parser.feed(html)
    assert parser.form and parser.form['method']=='post' and parser.form['data-kind']==slug
    assert {f[0] for f in spec['fields']}<=parser.names
    assert {'form_kind','request_id','reply_origin','company_website','consent'}<=parser.names
    assert parser.button and 'disabled' in parser.button
    assert ('action' in parser.form)==configured
    assert 'legacy-form-link' not in html and f'https://pratibhafoundation.org/{slug}/' not in html
    assert 'Email the foundation' not in html
    assert html.count('class="btn solid website-submit"')==1,slug
    assert spec.get('submit_label','Send enquiry' if slug=='contact' else 'Submit application') in html
    for field,options in spec.get('choices',{}).items():
        assert parser.options.get(field)==options,(slug,field)
    if slug=='contact':
        assert 'mailto:' in html, 'Keep direct email on Contact Us page'
print('PASS: native website forms, correct fields, no old-site redirect, safe disabled state')

# Events are the single source of all public promotions; draft data never reaches HTML.
with tempfile.TemporaryDirectory() as folder:
    temp=Path(folder)
    for name in ('content','assets','scripts'):
        shutil.copytree(R/name,temp/name)
    (temp/'uploads').mkdir()
    path=temp/'content/events.json'; data=json.loads(path.read_text())
    fixture={'event_id':'test-event','title':'Event fixture','date':'2030-01-02','description':'A test event, not an announcement.','status':'Published','image':['/uploads/slider-test-education.svg'],'feature_home':True,'feature_slider':True,'announcement_bar':True,'popup':True,'promotion_start':'2030-01-01','promotion_end':'2030-01-02','registration_deadline':'2030-01-01','registration_url':'https://example.org/register'}
    data['events']=[fixture,dict(fixture,event_id='private-draft',title='Private draft fixture',status='Draft')]
    path.write_text(json.dumps(data),encoding='utf-8')
    subprocess.run([sys.executable,str(temp/'scripts/build.py')],check=True,capture_output=True)
    html=(temp/'dist/index.html').read_text()
    assert html.count('data-slide="')==4 and 'data-campaign-event="test-event"' in html
    for surface in ('home','bar','popup'):
        assert f'data-event-surface="{surface}"' in html
    assert 'Private draft fixture' not in html and 'Private draft fixture' not in (temp/'dist/events/index.html').read_text()
    data['events'][0]['promotion_end']='2029-12-31'
    path.write_text(json.dumps(data),encoding='utf-8')
    subprocess.run([sys.executable,str(temp/'scripts/build.py')],check=True,capture_output=True)
    html=(temp/'dist/index.html').read_text()
    assert html.count('data-slide="')==3 and 'Event fixture' not in html
print('PASS: unified event promotion, draft exclusion and invalid range rejection')



# Verify actual CMS entries, not just synthetic fixtures. The initial HTML must
# already place published events into the right list and hide empty messages.
from datetime import datetime, date
from zoneinfo import ZoneInfo
class EventHTML(HTMLParser):
    def __init__(self):
        super().__init__(); self.stack=[]; self.cards=[]; self.features=[]; self.empty={}
    def handle_starttag(self,tag,attrs):
        a=dict(attrs); classes=set(a.get('class','').split())
        if 'event-list-card' in classes:
            self.cards.append((a['data-event-id'],next((c for _,c in reversed(self.stack) if 'event-upcoming-list' in c or 'event-past-list' in c),set())))
        if 'event-feature-card' in classes: self.features.append((a['data-event-id'],'hidden' not in a))
        for name in ('no-upcoming','no-past','upcoming-events'):
            if name in classes: self.empty[name]='hidden' in a
        if tag not in ('area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'): self.stack.append((tag,classes))
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:
                del self.stack[i:]; break
actual=EventHTML(); actual.feed((D/'events/index.html').read_text())
homepage=EventHTML(); homepage.feed((D/'index.html').read_text())
today=datetime.now(ZoneInfo('Asia/Kolkata')).date()
data=json.loads((R/'content/events.json').read_text())
expected_upcoming=[]; expected_past=[]; expected_feature=[]
import re, hashlib
for item in data.get('events') or []:
    status=str(item.get('status') or 'draft').strip().lower()
    if status not in ('published','upcoming','past event','completed','registration closed') or not str(item.get('title') or '').strip(): continue
    try: day=date.fromisoformat(str(item.get('date')))
    except ValueError: continue
    key=str(item.get('event_id') or '').strip().lower()
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,79}',key): key=day.isoformat()+'-'+hashlib.sha256(item['title'].encode()).hexdigest()[:10]
    if key in expected_upcoming+expected_past: continue
    past=day<today or status in ('past event','completed')
    (expected_past if past else expected_upcoming).append(key)
    if not past and item.get('feature_home') is not False:
        try:
            start=date.fromisoformat(item['promotion_start']) if item.get('promotion_start') else date(1900,1,1)
            end=date.fromisoformat(item['promotion_end']) if item.get('promotion_end') else day
            if start<=today<=min(day,end): expected_feature.append(key)
        except (ValueError,TypeError): pass
assert set(expected_upcoming)=={key for key,classes in actual.cards if 'event-upcoming-list' in classes}
assert set(expected_past)=={key for key,classes in actual.cards if 'event-past-list' in classes}
assert actual.empty['no-upcoming']==bool(expected_upcoming)
assert actual.empty['no-past']==bool(expected_past)
assert set(expected_feature)=={key for key,visible in homepage.features if visible}
assert homepage.empty.get('upcoming-events',True)==(not expected_feature)
print('PASS: real CMS events rendered in correct IST upcoming/archive sections and homepage on initial HTML')

# All pages share the simplified main nav; volunteer remains accessible elsewhere.
from html import unescape
for p in D.rglob('index.html'):
    markup=p.read_text()
    nav=markup.split('id="navigation"',1)[1].split('</nav>',1)[0]
    assert re.findall(r'<a [^>]*>([^<]+)</a>',nav)==['Home','About us','Our work','Gallery','Events','Contact'],p
    assert 'Become a volunteer' in markup,p
    for item in settings.get('social_links') or []:
        if str(item.get('url') or '').startswith('https://') and item.get('label'):
            target=unescape(item['url'])
            assert markup.count('class="social-icon"')>=2,p
            assert target in unescape(markup),p
print('PASS: simplified navigation, editable optional team testimonies and social links')

# Reach values are CMS-owned, with no fixed figures in the generator.
reach=next(x for x in next(x for x in config['content'] if x['name']=='settings')['fields'] if x['name']=='impact')
assert reach['list'] is True and all(x.get('required') for x in reach['fields'])
assert 'assets/spacing.css?' in (D/'index.html').read_text()
with tempfile.TemporaryDirectory() as folder:
    temp=Path(folder)
    for name in ('content','assets','scripts'):
        shutil.copytree(R/name,temp/name)
    (temp/'uploads').mkdir()
    path=temp/'content/settings.json'
    changed=json.loads(path.read_text())
    changed['theme']='master'
    changed['impact']=[{'value':'40,000+','label':'Children'},{'value':'1,200','label':'Women'},{'value':'0','label':'New category'},{'label':'Incomplete'}]
    path.write_text(json.dumps(changed),encoding='utf-8')
    subprocess.run([sys.executable,str(temp/'scripts/build.py')],check=True,capture_output=True)
    html=(temp/'dist/index.html').read_text()
    assert html.count('class="impact-stat"')==3
    assert 'data-theme="master"' in html
    assert all('data-theme="master"' in p.read_text() for p in (temp/'dist').rglob('index.html'))
    assert (temp/'dist/assets/master.css').is_file()
    assert 'data-count="40000" data-suffix="+">40,000+' in html
    assert 'data-count="1200" data-suffix="">1,200' in html
    assert 'data-count="0" data-suffix="">0' in html
    assert 'New category' in html and 'Incomplete' not in html
    assert '33,500+' not in html
print('PASS: CMS reach updates, new categories and compact shared stylesheet')

# Approved hero watermark is local, decorative, and limited to the Editorial hero.
from xml.etree import ElementTree as ET
asset=D/'assets/world-map-overlay.svg'
assert asset.is_file()
root=ET.parse(asset).getroot()
assert root.tag=='{http://www.w3.org/2000/svg}svg'
assert root.attrib['viewBox']=='0 0 1080 435'
shape=root.find('{http://www.w3.org/2000/svg}path')
assert shape is not None and len(shape.attrib['d'])>10000
assert shape.attrib['fill-opacity']=='.105'
assert len(root)==1
style=(D/'assets/carousel.css').read_text()
assert style.count('background-image:url("world-map-overlay.svg")')==1
assert 'body[data-theme="editorial"] .hybrid-hero{' in style
assert 'class="hero hybrid-hero"' in (D/'index.html').read_text()
assert all('class="hero hybrid-hero"' not in p.read_text() for p in D.rglob('index.html') if p.parent!=D)
print('PASS: local world map asset, low-opacity land silhouette and homepage-only hero scope')

# Original portrait restoration provenance: check the migration inventory itself,
# while allowing future CMS edits/removal rather than locking member image fields.
import hashlib
mapping=json.loads((R/'docs/team-portrait-mapping.json').read_text())
inventory=json.loads((R/'docs/original-media-inventory.json').read_text())
migration=json.loads((R/'docs/media-migration-report.json').read_text())['assets']
assert len(mapping['members'])==7
assert len({m['local'] for m in mapping['members']})==7
for member in mapping['members']:
    named=[x for x in inventory['media'] if x['page']=='team/' and x['heading']==member['name']]
    assert len(named)==1 and named[0]['images'][0]['url']==member['source']
    asset=migration[member['source']]
    assert asset['local']==member['local'] and asset['sha256']==member['sha256']
    local=R/member['local'].lstrip('/')
    assert local.is_file() and local.stat().st_size==member['bytes']
    assert hashlib.sha256(local.read_bytes()).hexdigest()==member['sha256']
print('PASS: seven unique original team portrait source mappings and migrated asset hashes')

# CMS and generator support the same four selectable themes.
theme_field=next(x for x in next(x for x in config['content'] if x['name']=='settings')['fields'] if x['name']=='theme')
assert [x['value'] for x in theme_field['options']['values']]==['roots','hope','editorial','master']
assert 'assets/master.css?' in (D/'index.html').read_text()
print('PASS: fourth CMS theme, Master, static publishing and shared content')

# All permanent native forms share one aligned heading-and-form section.
for slug,spec in schema.items():
    markup=(D/slug/'index.html').read_text()
    assert markup.count('class="section form-section"')==1,slug
    form_section=markup.split('class="section form-section"',1)[1].split('</section>',1)[0]
    assert 'class="section-head"' in form_section and 'class="form-entry website-form-entry"' in form_section
    assert form_section.index('class="section-head"')<form_section.index('class="form-entry website-form-entry"')
    wide={'volunteer':{'full_name','organisation'},'internship-program':{'full_name','start_date'},'contact':{'phone'},'partnerships':set()}[slug]
    for key in wide:
        assert f'class="website-field form-wide"><label for="website-{key}"' in form_section,(slug,key)
    if slug=='contact':
        assert 'class="section contact-details-section"' in markup and 'class="contact-grid"' in markup
print('PASS: aligned form sections and full-row unpaired inputs, with existing backend schema')

# The footer slogan is shared and must retain its full original wording.
for p in D.rglob('index.html'):
    assert '<h2>We can’t help everyone, but everyone can help someone</h2>' in p.read_text(),p
print('PASS: unchanged shared footer wording')

assert not (D/'assets/simple.css').exists()
