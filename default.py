# Import required libraries
import urllib,urllib.parse,urllib.request,re,sys,xbmcplugin,xbmcgui,xbmcaddon,xbmc,xbmcvfs,os,string

import json, time
from http.server import HTTPServer, BaseHTTPRequestHandler
from uuid import uuid4
from urllib.parse import urljoin, urlsplit

kodi_version = xbmc.getInfoLabel('System.BuildVersion')
try:
    kodi_version = int(kodi_version.split(".")[0])
except (ValueError, IndexError):
    kodi_version = 0  # Default to 0 if something goes wrong

def OPEN_URL(url):
    req = urllib.request.Request(url)
    req.add_header('User-Agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/87.0.4280.66 Safari/537.36')
    try:
       response = urllib.request.urlopen(req)
    except:
       print("ERROR: Unable to open requested url: " + url)
       return ""

    try:
       link=response.read().decode(response.headers.get_content_charset('utf8'))
    except:
       print("WARNING: Charset not set for: " + url)
       # If charset is not available, fall back to default for all content
       link=result.decode('utf8')

    response.close()
    return link


# MAIN MENU
def MAINMENU():
    addDir('[COLOR '+newfont+']'+'Searches[/COLOR]-[COLOR '+newfont+']'+'Y[/COLOR]ouTube LITE','url',5003,art+'Main/Search.png','none',1)
    addDir('[COLOR '+newfont+']'+'F[/COLOR]avorites','switch=display',2,art+'Main/favorites.png','none',1)
    setView('DEFAULT')


# MODE 2 - adds, removes, and lists favorites
def FAVORITES(switch,name,iconimage,url):
    global updateScreen

    url=url.replace(' ','%20')
    iconimage=iconimage.replace(' ','%20')

    IMAGE = os.path.join(ADDON.getAddonInfo('path'), 'icon.png')

    db = database.connect( db_dir );cur = db.cursor()
    if switch == 'add':
        sql = "INSERT OR REPLACE INTO favourites (track_name,iconimage,url) VALUES(?,?,?)"
        cur.execute(sql, (name,iconimage.replace(Kfolder,''),url.replace(Kfolder,'')))
        db.commit(); db.close()
        xbmc.executebuiltin('Notification('+name+',Added to Favorites,2000,'+IMAGE+')')
        xbmc.executebuiltin("Container.Refresh")
    if switch == 'delete':
        cur.execute("DELETE FROM favourites WHERE track_name='%s'"%name)
        db.commit(); db.close()
        xbmc.executebuiltin('Notification('+name.replace('  ',' ')+',Deleted from Favorites,2000,'+IMAGE+')')
        xbmc.executebuiltin("Container.Refresh")
    if switch == 'display':
        cur.execute("SELECT * FROM favourites")
        cached = cur.fetchall()
        favExists = False
        if cached:
            for name,artist,track,iconimage,url in cached:
                favExists = True
                addLink(name,url,iconimage,'')
        db.close()
        if favExists == False:
          xbmc.executebuiltin('Notification('+name.replace('  ',' ')+',No Favorites Exist,2000,'+IMAGE+')')
          updateScreen=True
          MAINMENU()
          #xbmc.executebuiltin('Container.Update(%s?mode=None&name=&url=None, true)'% (sys.argv[0]))
        else:
          updateScreen=False
          setView('VIDEO')


# List of previous search's and new search link
def FirstSearchDir():
    favs = ADDON.getSetting('favs').split(',')
    favExists = False
    for title in favs:
        if len(title)>0:
            favExists = True
            break

    if favExists == False:
      SEARCH("url")
    else:
      addDir('[COLOR '+newfont+']'+'New Search[/COLOR]-YouTube LITE','url',3,art+'Main/Search.png','none',1)
      for title in favs:
         if len(title)>0:
            addDir(title.title(),title.lower(),3,art+'Main/Search.png','none',1)

      setView('DEFAULT')


def PlayListHandler(url):
        TXT='https://www.youtube.com/watch?v=%s' % (url.replace(' ','+').replace("\\u0026","&"))
        html=OPEN_URL(TXT)
        html=html[html.find('"playlist":{"playlist"'):html.find('"currentIndex"')]

        # NOTE: the current element in the loop contains the title for the NEXT element
        link=html.split('watch?v=')
        for i, p in enumerate(link):
            nextLink = link[(i+1) % len(link)]
            p=p.replace('\\"',"")

            # Get the title from this element
            name = ""
            if '{"title":{"accessibility":{"accessibilityData":{"label":"' in p:
                name = p.split('{"title":{"accessibility":{"accessibilityData":{"label":"')[1]
            name = name.split('"')[0]
            name = str(name).replace("&#39;","'").replace("&amp;","and").replace("&#252;","u").replace("&quot;","").replace("[","").replace("]","").replace("-"," ")

            # Everything else from the next element
            if ':"buy or rent"' in nextLink.lower():
                continue

            url=nextLink.split('"')[0]
            if "\\u0026" in url:
               url=url.split("\\u0026")[0]
            if '&amp' in url:
               url = url.split('&amp')[0]
            iconimage = 'http://i.ytimg.com/vi/%s/0.jpg' % url
            if not 'video_id' in name:
                 if not '_title_' in name:
                    if not 'video search' in name.lower():
                        addLink(name,url,iconimage,'')

        setView('VIDEO')


def HtmlToResults(html):
    link = html.split('watch?v=')

    if len(link) < 2:
        print("Error: No valid video links found in the provided HTML.")
        return

    for i, p in enumerate(link):
        if i + 1 >= len(link):
            break  # Prevents out-of-bounds access

        nextLink = link[i + 1]  # Safe access
        p = p.replace('\\"', "")

        # Get the title from this element
        name = ""
        if ',"title":{"simpleText":"' in p:
            parts = p.split(',"title":{"simpleText":"')
            if len(parts) > 1:
                name = parts[1].split('"')[0]

        elif ',"title":{"runs":[{"text":"' in p:
            parts = p.split(',"title":{"runs":[{"text":"')
            if len(parts) > 1:
                name = parts[1].split('"')[0]

        name = str(name).replace("&#39;", "'").replace("&amp;", "and").replace(
            "&#252;", "u").replace("&quot;", "").replace("[", "").replace("]", "").replace("-", " ")

        # Everything else from the next element
        if ':"buy or rent"' in nextLink.lower():
            continue

        # Validate `nextLink` before accessing it
        if '"' not in nextLink:
            print("Warning: Malformed nextLink, skipping")
            continue

        url = nextLink.split('"')[0]
        print("URL:" + url)

        if '&amp' in url:
            url = url.split('&amp')[0]
        if '\\u0026' in url:
            url = url.split('\\u0026')[0]

        iconimage = ""
        if "\\u0026list=" in url:
            iconimage = "DefaultFolder.png"
            addDir(name, url, 99, 'DefaultFolder.png', 'none', 1)
        else:
            if not url.strip():
                print("Warning: Skipping empty URL")
                continue

            if iconimage == "":
                iconimage = f'http://i.ytimg.com/vi/{url}/0.jpg'

            if 'video_id' not in name and '_title_' not in name and 'video search' not in name.lower():
                addLink(name, url, iconimage, '')


def SEARCH(search_entered):
        global updateScreen

        favs = ADDON.getSetting('favs').split(',')
        if 'url' in search_entered:
            keyboard = xbmc.Keyboard('', 'YOUTUBE LITE')
            keyboard.doModal()
            if keyboard.isConfirmed() and len(keyboard.getText())>0:
               search_entered = keyboard.getText()
            else:
               # User cancelled search
               updateScreen=True

               favExists = False
               for title in favs:
                   if len(title)>0:
                       favExists = True
                       break
               if favExists == False:
                   xbmc.executebuiltin('Container.Update(%s?mode=None&name=&url=None, "replace")'% (sys.argv[0]))
                   return True
               else:
                   return False

        updateScreen=False
        search_entered = search_entered.replace(',', '').lower()

        if len(search_entered.replace(' ','')) == 0:
            return False

        TXT='https://www.youtube.com/results?search_query=%s&hl=en-GB'  % (search_entered.replace(' ','+'))
        html=OPEN_URL(TXT)
        if not search_entered in favs:
            favs.append(search_entered.lower())
            ADDON.setSetting('favs', ','.join(favs))

        HtmlToResults(html)
        setView('VIDEO')
        return True


def addDir(name,url,mode,iconimage,fanart,number):
        u=sys.argv[0]+"?url="+urllib.parse.quote_plus(url)+"&mode="+str(mode)+"&name="+urllib.parse.quote_plus(name)+"&iconimage="+urllib.parse.quote_plus(iconimage)+"&fanart="+urllib.parse.quote_plus(fanart)+"&number="+str(number)
        name = ''.join([x for x in name if x in string.printable])
        if name.replace(" ","") == "":
            return
        liz=xbmcgui.ListItem(name, offscreen=True)
        liz.setArt({'icon':'DefaultFolder.png'})
        liz.setArt({'thumb':iconimage})
        liz.setArt({'fanart':fanart})

        if kodi_version < 20:
            liz.setInfo( type="Video", infoLabels={ "Title": name } )
        else:
            tags = liz.getVideoInfoTag()
            tags.setTitle(name)

        menu=[]
        if (mode == 3 or mode==16) and url!='url' :
            menu.append(('[COLOR orange]Remove Search[/COLOR]','Container.Update(%s?mode=5002&name=%s&url=url)'% (sys.argv[0],name)))
            liz.addContextMenuItems(items=menu, replaceItems=False)
        if (mode == 2000)or mode==103 or mode==203:
            if mode ==203:
                liz.setProperty("IsPlayable","true")
            xbmcplugin.addDirectoryItem(handle=int(sys.argv[1]),url=u,listitem=liz, isFolder=False)
        else:
            xbmcplugin.addDirectoryItem(handle=int(sys.argv[1]),url=u,listitem=liz, isFolder=True)
        if not mode==1 and mode==20 and mode==19:
            xbmcplugin.addSortMethod(int(sys.argv[1]), xbmcplugin.SORT_METHOD_LABEL)


def addLink(name,url,iconimage,fanart,showcontext=True):
    u=sys.argv[0]+"?url="+urllib.parse.quote_plus(url)+"&mode=6003&name="+urllib.parse.quote_plus(name)+"&iconimage="+urllib.parse.quote_plus(iconimage)+"&fanart="+urllib.parse.quote_plus(fanart)
    name = ''.join([x for x in name if x in string.printable])
    if name.replace(" ","") == "":
        return
    cmd = 'plugin://plugin.video.youtube/?path=root/video&action=download&videoid=%s' % url
    liz=xbmcgui.ListItem(name, offscreen=True)
    liz.setArt({'icon':'DefaultVideo.png'})
    liz.setArt({'thumb':iconimage})
    liz.setArt({'fanart':fanart})

    if kodi_version < 20:
        liz.setInfo( type="Video", infoLabels={ "Title": name } )
    else:
        tags = liz.getVideoInfoTag()
        tags.setTitle(name)

    liz.setProperty("IsPlayable","true")
    menu = []
    if showcontext:
          if mode!=2:
              found=False
              db = database.connect( db_dir );cur = db.cursor()
              cur.execute("SELECT * FROM favourites")
              cached = cur.fetchall()
              if cached:
                  for fname,artist,track,ficonimage,furl in cached:
                     if url == furl:
                          found=True
                          menu.append(('[COLOR red]Remove[/COLOR] from YouTube LITE Favorites','RunPlugin(%s?mode=2&iconimage=%s&url=%s&name=%s&switch=%s)' %(sys.argv[0],iconimage,url,name,'delete')))
                          break
              db.close()
              if not found:
                  menu.append(('[COLOR green]Add[/COLOR] to YouTube LITE Favorites','RunPlugin(%s?mode=2&iconimage=%s&url=%s&name=%s&switch=%s)' %(sys.argv[0],iconimage,url,name,'add')))
          else:
              menu.append(('[COLOR red]Remove[/COLOR] from YouTube LITE Favorites','RunPlugin(%s?mode=2&iconimage=%s&url=%s&name=%s&switch=%s)' %(sys.argv[0],iconimage,url,name,'delete')))

    liz.addContextMenuItems(items=menu, replaceItems=False)
    xbmcplugin.addDirectoryItem(handle=int(sys.argv[1]),url=u,listitem=liz,isFolder=False)

# Internal playback quality and FFmpeg Direct helpers.
def GetMaxVideoHeight():
    quality = ADDON.getSetting('video_quality').strip().lower()
    return {'sd': 480, '720p': 720, '1080p': 1080, 'max': None,
            '0': 480, '1': 720, '2': 1080, '3': None}.get(quality, 1080)


def EnsureFFmpegDirectEnabled():
    addon_id = 'inputstream.ffmpegdirect'

    def rpc(method, params):
        return json.loads(xbmc.executeJSONRPC(json.dumps({
            'jsonrpc': '2.0', 'method': method, 'params': params, 'id': 1
        })))

    try:
        params = {'addonid': addon_id, 'properties': ['enabled']}
        details = rpc('Addons.GetAddonDetails', params).get('result', {}).get('addon')
        if not details:
            return False
        if details.get('enabled') is True:
            return True
        rpc('Addons.SetAddonEnabled', {'addonid': addon_id, 'enabled': True})
        details = rpc('Addons.GetAddonDetails', params).get('result', {}).get('addon', {})
        return details.get('enabled') is True
    except Exception:
        return False


_ATTR = re.compile(r'([A-Z0-9-]+)=("[^"]*"|[^,]*)')
_AUDIO = ('mp4a', 'ac-3', 'ec-3', 'opus', 'flac', 'alac', 'aac', 'mp3')


def _attrs(line):
    return dict(_ATTR.findall(line.split(':', 1)[1]))


def _value(attrs, key, default=''):
    return attrs.get(key, default).strip('"')


def _tag(name, attrs):
    return name + ':' + ','.join(k + '=' + v for k, v in attrs.items())


def _remote(base, uri):
    url = urljoin(base, uri)
    if ('{$' in url or any(c in url for c in '\r\n"')
            or urlsplit(url).scheme not in ('http', 'https')
            or not urlsplit(url).netloc):
        raise ValueError('Unsupported HLS URI')
    return url


def _number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0


def select_master(text, base, max_height=None):
    """Return (score, filtered master, selected video URL, audio URL).
    Read the authoritative AUDIO group from the actual master, not format order.
    """
    lines = [s.strip() for s in text.lstrip('\ufeff').splitlines() if s.strip()]
    if not lines or lines[0] != '#EXTM3U':
        raise ValueError('Not an HLS manifest')
    if any(s.startswith(('#EXT-X-SESSION-KEY:', '#EXT-X-DEFINE:')) for s in lines):
        raise ValueError('Unsupported HLS master features')
    groups = {}
    for line in lines:
        if line.startswith('#EXT-X-MEDIA:'):
            attrs = _attrs(line)
            if _value(attrs, 'TYPE') == 'AUDIO':
                groups.setdefault(_value(attrs, 'GROUP-ID'), []).append(attrs)
    candidates = []
    pending = None
    for line in lines:
        if line.startswith('#EXT-X-STREAM-INF:'):
            pending = _attrs(line)
        elif line.startswith('#'):
            continue
        elif pending is not None:
            attrs, pending = pending, None
            res = re.fullmatch(r'(\d+)[xX](\d+)', _value(attrs, 'RESOLUTION'))
            if not res or not _number(_value(attrs, 'BANDWIDTH')) or 'VIDEO' in attrs:
                continue
            width, height = map(int, res.groups())
            if not width or not height or (max_height is not None and height > max_height):
                continue
            video_url = _remote(base, line)
            audio = None
            audio_url = None
            group = _value(attrs, 'AUDIO')
            if group:
                # Preserve the source's default/original audio preference.
                members = groups.get(group, [])
                if not members:
                    continue
                audio = max(members, key=lambda a: (
                    _value(a, 'DEFAULT') == 'YES',
                    _value(a, 'AUTOSELECT') == 'YES',
                    'describes-video' not in _value(a, 'CHARACTERISTICS'))).copy()
                if 'URI' in audio:
                    audio_url = _remote(base, _value(audio, 'URI'))
                    audio['URI'] = '"' + audio_url + '"'
                # Only one rendition remains in this group.
                audio['DEFAULT'] = audio['AUTOSELECT'] = 'YES'
            elif not any(c.strip().lower().startswith(_AUDIO)
                         for c in _value(attrs, 'CODECS').split(',')):
                # A video-only variant with no audio group cannot be played safely.
                continue
            # Do not leave references to omitted subtitle or caption groups.
            attrs.pop('SUBTITLES', None)
            if 'CLOSED-CAPTIONS' in attrs:
                attrs['CLOSED-CAPTIONS'] = 'NONE'
            score = (height, width, _number(_value(attrs, 'FRAME-RATE')),
                     _number(_value(attrs, 'AVERAGE-BANDWIDTH') or _value(attrs, 'BANDWIDTH')))
            candidates.append((score, attrs, video_url, audio, audio_url))
    if not candidates:
        raise ValueError('No video rendition with associated audio')
    score, attrs, video_url, audio, audio_url = max(candidates, key=lambda c: c[0])
    output = ['#EXTM3U']
    output.extend(s for s in lines if s.startswith('#EXT-X-VERSION:')
                  or s == '#EXT-X-INDEPENDENT-SEGMENTS')
    if audio is not None:
        output.append(_tag('#EXT-X-MEDIA', audio))
    output.extend((_tag('#EXT-X-STREAM-INF', attrs), video_url))
    return score, '\n'.join(output) + '\n', video_url, audio_url


def find_highest_hls(ydl, info, max_height):
    """Fetch and rank masters using the existing yt-dlp session."""
    from yt_dlp.networking import Request
    masters = {}
    for fmt in info.get('formats') or []:
        master = fmt.get('manifest_url')
        if (fmt.get('protocol') in ('m3u8', 'm3u8_native')
                and master and master.startswith(('https://', 'http://'))
                and fmt.get('url') and not fmt.get('has_drm')):
            masters.setdefault(master, fmt.get('http_headers') or info.get('http_headers') or {})
    if not masters:
        raise ValueError('No HLS master in extracted formats')
    best = None
    for master, headers in masters.items():
        try:
            with ydl.urlopen(Request(master, headers=headers)) as response:
                data = response.read(2 * 1024 * 1024 + 1)
                if len(data) > 2 * 1024 * 1024:
                    raise ValueError('HLS master too large')
                candidate = select_master(data.decode('utf-8-sig'), response.url, max_height) + (headers,)
            if best is None or candidate[0] > best[0]:
                best = candidate
        except Exception:
            # Try the other extracted masters if present; don't log signed URLs.
            continue
    if best is None:
        raise ValueError('Could not select a valid HLS master')
    return best


def open_selected_hls(candidate):
    """Serve only the selected master on loopback, not the video segments."""
    score, playlist, video_url, audio_url, headers = candidate
    body = playlist.encode('utf-8')
    route = '/' + uuid4().hex + '.m3u8'

    class ManifestServer(HTTPServer):
        def get_request(self):
            sock, addr = super().get_request()
            sock.settimeout(2)
            return sock, addr

    class ManifestHandler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, include_body):
            if self.path != route:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type', 'application/vnd.apple.mpegurl')
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Connection', 'close')
            self.end_headers()
            if include_body:
                self.wfile.write(body)
            self.server.served += 1
            self.close_connection = True

        def do_GET(self):
            self._send(True)

        def do_HEAD(self):
            self._send(False)

    server = ManifestServer(('127.0.0.1', 0), ManifestHandler)
    server.timeout = 0.25
    server.served = 0
    url = 'http://127.0.0.1:%d%s' % (server.server_port, route)
    # Use the same HTTP header forwarding as the original remote HLS path.
    # Never forward authentication/cookie headers to the local endpoint.
    options = urllib.parse.urlencode({k: v for k, v in headers.items()
        if k.lower() in ('user-agent', 'referer', 'origin', 'accept', 'accept-language')})
    return server, url, url + ('|' + options if options else '')


def serve_selected_hls(server, url, monitor, player):
    """Keep the tiny master available during playback/reopen; release on stop."""
    start = time.monotonic()
    last_playing = None
    try:
        while not monitor.abortRequested():
            server.handle_request()
            now = time.monotonic()
            try:
                playing = (player.isPlayingVideo() and
                           player.getPlayingFile().split('|', 1)[0] == url)
            except Exception:
                playing = False
            if playing:
                last_playing = now
            elif last_playing is not None and now - last_playing > 5:
                break
            elif last_playing is None and now - start > 60:
                break
    finally:
        server.server_close()
        xbmc.log('YouTube Lite: HLS endpoint closed (requests=%d)' % server.served, xbmc.LOGINFO)


def _direct_score(fmt):
    return (_number(fmt.get('height')), _number(fmt.get('width')),
            _number(fmt.get('fps')), _number(fmt.get('tbr')))


def _best_direct(info, max_height):
    candidates = []
    for fmt in (info.get('formats') or []) + [info]:
        if (fmt.get('protocol') not in ('http', 'https')
                or not (fmt.get('url') or '').startswith(('http://', 'https://'))
                or fmt.get('has_drm')
                or fmt.get('vcodec') in (None, 'none')
                or fmt.get('acodec') in (None, 'none')):
            continue
        height = _number(fmt.get('height'))
        if height <= 0 or (max_height is not None and height > max_height):
            continue
        candidates.append(fmt)
    return max(candidates, key=_direct_score) if candidates else None


def _resolve_internal(url, max_height):
    import yt_dlp as youtube_dl
    selector = 'best' if max_height is None else 'best[height<=%d]' % max_height
    direct = None
    hls = None
    # Retain default extraction and visionOS fallback, but probe the fallback
    # if a lower-resolution direct result would otherwise hide better HLS.
    for client in (None, 'visionos'):
        opts = {'format': selector, 'ignore_no_formats_error': True}
        if client:
            opts['extractor_args'] = {'youtube': {'player_client': [client]}}
        try:
            with youtube_dl.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False) or {}
                candidate = _best_direct(info, max_height)
                if candidate and (direct is None or _direct_score(candidate) > _direct_score(direct)):
                    direct = candidate
                # A direct stream at the ceiling wins; avoid an unnecessary HLS request.
                if direct and max_height is not None and _direct_score(direct)[0] == max_height:
                    break
                try:
                    candidate = find_highest_hls(ydl, info, max_height)
                    if hls is None or candidate[0] > hls[0]:
                        hls = candidate
                except Exception as e:
                    xbmc.log('YouTube Lite: %s HLS selection unavailable (%s)' % (
                        client or 'default', type(e).__name__), xbmc.LOGDEBUG)
        except Exception as e:
            xbmc.log('YouTube Lite: %s extraction failed (%s)' % (
                client or 'default', type(e).__name__), xbmc.LOGWARNING)
        if max_height is not None and hls and hls[0][0] == max_height:
            break
    # Prefer direct playback at equal height; it avoids HLS overhead.
    if hls and (direct is None or hls[0][0] > _direct_score(direct)[0]):
        return hls, hls[0][1], hls[0][0], True
    if direct:
        return direct['url'], int(_number(direct.get('width'))), int(_number(direct.get('height'))), False
    return '', 0, 0, False


def PlayYouTube(name,url,iconimage):
    url = 'https://www.youtube.com/watch?v=%s'% url
    print("YouTube Lite Playing: " + url)

    liz = xbmcgui.ListItem(name, offscreen=True)
    liz.setArt({'icon':'DefaultVideo.png'})
    liz.setArt({'thumb':iconimage})

    if kodi_version < 20:
        liz.setInfo(type='Video', infoLabels={'Title':name})
    else:
        tags = liz.getVideoInfoTag()
        tags.setTitle(name)

    ytAddon = ADDON.getSetting('youtube_player').lower()
    if ytAddon == "youtube addon":
        youtube='plugin://plugin.video.youtube/play/?video_id=%s'% url
        liz.setPath(str(youtube))
    else:
        max_height = GetMaxVideoHeight()
        xbmc.log('YouTube Lite: maximum video quality: %s' % (
            'Max' if max_height is None else '%dp' % max_height), xbmc.LOGINFO)
        streamURL, width, height, is_hls = _resolve_internal(url, max_height)
        if not streamURL:
            xbmc.executebuiltin('Notification('+name+',Failed to Play,2000,' + os.path.join(ADDON.getAddonInfo('path'), 'icon.png') + ')')
            xbmcplugin.setResolvedUrl(int(sys.argv[1]), False, liz)
            return
        if is_hls:
            server = None
            try:
                monitor, player = xbmc.Monitor(), xbmc.Player()
                server, local_url, streamURL = open_selected_hls(streamURL)
            except Exception as e:
                if server is not None:
                    server.server_close()
                xbmc.log('YouTube Lite: HLS endpoint failed (%s)' % type(e).__name__, xbmc.LOGERROR)
                xbmcplugin.setResolvedUrl(int(sys.argv[1]), False, liz)
                return
            if FFMPEG_DIRECT_AVAILABLE:
                liz.setProperty('inputstream', 'inputstream.ffmpegdirect')
                liz.setProperty('inputstream.ffmpegdirect.manifest_type', 'hls')
                liz.setProperty('inputstream.ffmpegdirect.open_mode', 'ffmpeg')
                liz.setProperty('inputstream.ffmpegdirect.is_realtime_stream', 'false')
                engine = 'FFmpeg Direct'
            else:
                liz.setProperty('inputstream', 'inputstream.ffmpeg')
                engine = 'native FFmpeg'
            liz.setMimeType('application/vnd.apple.mpegurl')
            liz.setContentLookup(False)
        else:
            engine = 'direct A/V'
        xbmc.log('YouTube Lite: selected %dx%d via %s' % (width, height, engine), xbmc.LOGINFO)
        liz.setProperty("IsPlayable", "true")
        liz.setPath(streamURL)
        if is_hls:
            xbmc.log('YouTube Lite: resolving filtered HTTP HLS master', xbmc.LOGINFO)
            try:
                xbmcplugin.setResolvedUrl(int(sys.argv[1]), True, liz)
            except Exception:
                server.server_close()
                raise
            serve_selected_hls(server, local_url, monitor, player)
            return

    xbmcplugin.setResolvedUrl(int(sys.argv[1]), True, liz)


def setView(viewType):
    if viewType=="VIDEO":
        xbmc.executebuiltin("Container.SetViewMode(500)")
        xbmcplugin.setContent(int(sys.argv[1]), "movies")
        xbmc.executebuiltin("Container.SetViewMode(500)")
    else:
        xbmc.executebuiltin("Container.SetViewMode(55)")


def get_params():
        param=[]
        paramstring=sys.argv[2]
        if len(paramstring)>=2:
                params=sys.argv[2]
                cleanedparams=params.replace('?','')
                if (params[len(params)-1]=='/'):
                        params=params[0:len(params)-2]
                pairsofparams=cleanedparams.split('&')
                param={}
                for i in range(len(pairsofparams)):
                        splitparams={}
                        splitparams=pairsofparams[i].split('=')
                        if (len(splitparams))==2:
                                param[splitparams[0]]=splitparams[1]

        return param



# Initialize all our stuff
THESITE ='youtubelite'
Kfolder= 'youtubelite'
updateScreen=False
cacheList=False

ADDON = xbmcaddon.Addon(id='plugin.video.ytlite')
FFMPEG_DIRECT_AVAILABLE = EnsureFFmpegDirectEnabled()
db_dir = os.path.join(xbmcvfs.translatePath("special://database"), 'YTLite.db')

datapath = xbmcvfs.translatePath(ADDON.getAddonInfo('profile'))
newfont=ADDON.getSetting('newfont').lower()

if os.path.exists(datapath)==False:
    os.mkdir(datapath)

art= "%s/Art/"%ADDON.getAddonInfo("path")
from sqlite3 import dbapi2 as database

db = database.connect(db_dir)
db.execute('CREATE TABLE IF NOT EXISTS favourites (track_name, artist, track, iconimage, url)')
db.commit()
db.close()

params=get_params()
url=None
name=None
mode=None
iconimage=None
fanart=None

try:
        url=urllib.parse.unquote_plus(params["url"])
except:
        pass
try:
        name=urllib.parse.unquote_plus(params["name"])
except:
        pass
try:
        iconimage=urllib.parse.unquote_plus(params["iconimage"])
except:
        pass
try:
        switch=urllib.parse.unquote_plus(params["switch"])
except:
        switch='display'
try:
        mode=int(params["mode"])
except:
        pass
try:
        fanart=urllib.parse.unquote_plus(params["fanart"])
except:
        pass
try:
        number=int(params["number"])
except:
        pass
try:
        split=int(params["split"])
except:
        pass



# Print (Debug) All Values
#print("Mode: " + str(mode))
#print("URL: " + str(url))
#print("Name: " + str(name))
#print("IconImage: " + str(iconimage))
#print("FanartImage: " + str(fanart))
#try:print("number: " + str(number))
#except:pass



# Now we can RUN!
if mode==None or url==None or len(url)<1:
    MAINMENU()


elif mode==2:
    FAVORITES(switch,name,iconimage,url)


elif mode == 5003:
    FirstSearchDir()


elif mode==3:
    if not SEARCH(url):
       FirstSearchDir()
    else:
       cacheList=True


elif mode == 5002:
    favs = ADDON.getSetting('favs').split(",")
    try:
        favs.remove(name.lower())
        ADDON.setSetting('favs', ",".join(favs))
    except:pass
    updateScreen=True
    FirstSearchDir()


elif mode == 6003:
    PlayYouTube(name,url,iconimage)

elif mode == 99:
    PlayListHandler(url)

if mode != 6003:
    xbmcplugin.endOfDirectory(int(sys.argv[1]), cacheToDisc=cacheList, updateListing=updateScreen)
