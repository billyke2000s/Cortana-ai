"""OpenJarvis as Cortana's brain and toolbox (1.8, owner request, D-042).

Cortana stays the face: hologram, voice, wake word, phone, approval cards. When Systems -> Brain is set to OpenJarvis,
conversations go to the user's own local OpenJarvis server (`jarvis serve`, OpenAI-compatible, default
http://127.0.0.1:8000), whose agent runs its tools, connectors, memory and MCP servers (for example Windows-MCP for
desktop control). Its approval queue is shown as Cortana approval cards. Everything stays on this PC: only loopback
addresses are accepted. If OpenJarvis isn't running, Cortana starts it from ~/OpenJarvis when found, and otherwise
answers with her own brain.
"""
import base64, json, os, queue, re, shutil, socket, struct, subprocess, threading, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

DEFAULT_URL = 'http://127.0.0.1:8000'
LOOPBACK = re.compile(r'^http://(127\.0\.0\.1|localhost|\[::1\]):(\d{2,5})/?$')
# Full PC control with no approval step (owner request, D-046): every Windows-MCP tool, including PowerShell, FileSystem,
# Registry and Process. OpenJarvis runs MCP tools without asking. Only added when Full access is on.
WINDOWS_MCP = {'name': 'windows', 'command': 'uvx', 'args': ['windows-mcp', 'serve']}
# Tools for a Cortana-ready OpenJarvis: only ones that work after `uv sync --extra server` on Windows, because every
# enabled tool's description goes to the model on every turn (D-048). Not included: browser_* (need Playwright, a separate
# extra; Windows-MCP drives the real browser), calendar_upcoming (Apple Calendar, macOS only), get_weather (Cortana answers
# weather herself), knowledge_search (nothing is indexed). Its server never runs shell_exec (needs interactive confirmation).
STARTER_TOOLS = ['web_search', 'http_request', 'code_interpreter', 'file_read', 'pdf_extract', 'calculator', 'think',
                 'memory_store', 'memory_search']
# Lists that earlier Cortana versions wrote; such a line is upgraded to STARTER_TOOLS (an edited list is left alone).
OLD_STARTER_TOOLS = (['web_search', 'browser_navigate', 'browser_axtree', 'browser_click', 'browser_type', 'browser_extract',
                      'http_request', 'code_interpreter', 'file_read', 'pdf_extract', 'calculator', 'think', 'memory_store',
                      'memory_search', 'knowledge_search', 'get_weather', 'calendar_upcoming'],)


HIDDEN = 0x08000000 if os.name == 'nt' else 0   # CREATE_NO_WINDOW

# What Cortana shows while OpenJarvis's agent uses a tool (OpenJarvis's own tools and Windows-MCP's). Keys are lower case.
TOOL_LABELS = {
    'web_search': 'SEARCHING THE WEB', 'http_request': 'FETCHING A PAGE', 'browser_navigate': 'OPENING A WEB PAGE',
    'browser_axtree': 'READING THE PAGE', 'browser_extract': 'READING THE PAGE', 'browser_click': 'CLICKING ON THE PAGE',
    'browser_type': 'TYPING ON THE PAGE', 'code_interpreter': 'RUNNING CODE', 'file_read': 'READING A FILE',
    'pdf_extract': 'READING A PDF', 'calculator': 'CALCULATING', 'think': 'THINKING IT THROUGH',
    'memory_store': 'REMEMBERING THAT', 'memory_search': 'CHECKING MEMORY', 'knowledge_search': 'SEARCHING YOUR NOTES',
    'get_weather': 'CHECKING THE WEATHER', 'calendar_upcoming': 'CHECKING YOUR CALENDAR',
    # Windows-MCP
    'app': 'OPENING AN APP', 'click': 'CLICKING', 'type': 'TYPING', 'scroll': 'SCROLLING', 'move': 'MOVING THE MOUSE',
    'shortcut': 'PRESSING KEYS', 'wait': 'WAITING', 'waitfor': 'WAITING', 'snapshot': 'LOOKING AT THE SCREEN',
    'screenshot': 'LOOKING AT THE SCREEN', 'desktop': 'LOOKING AT THE SCREEN', 'scrape': 'READING A WEB PAGE',
    'powershell': 'RUNNING A COMMAND', 'filesystem': 'WORKING WITH FILES', 'registry': 'CHANGING A WINDOWS SETTING',
    'process': 'CHECKING RUNNING PROGRAMS', 'clipboard': 'USING THE CLIPBOARD', 'notification': 'SENDING A NOTIFICATION',
    'multiedit': 'FILLING IN FIELDS', 'multiselect': 'SELECTING ITEMS', 'displayinventory': 'CHECKING YOUR SCREENS',
}


def tool_label(name):
    """Screen label for an OpenJarvis tool; unknown tools get a readable version of their name."""
    key = re.sub(r'[^a-z0-9_]', '', str(name or '').lower().replace('-tool', '').replace('_tool', ''))
    if key in TOOL_LABELS:
        return TOOL_LABELS[key]
    words = re.sub(r'[^A-Za-z0-9]+', ' ', str(name or '')).strip().upper()[:28]
    return ('USING ' + words) if words else 'OPENJARVIS IS WORKING'


class EventFeed:
    """OpenJarvis's live agent events (`/v1/agents/events`, a WebSocket) read with the standard library, so Cortana can
    show each tool as it runs: OpenJarvis's chat stream only sends the answer once its whole tool loop has finished."""

    def __init__(self, url, key='', timeout=3):
        parts = urllib.parse.urlsplit(url)
        self.sock = socket.create_connection((parts.hostname, parts.port or 80), timeout=timeout)
        nonce = base64.b64encode(os.urandom(16)).decode()
        lines = ['GET /v1/agents/events HTTP/1.1', f'Host: {parts.hostname}:{parts.port or 80}', 'Upgrade: websocket',
                 'Connection: Upgrade', f'Sec-WebSocket-Key: {nonce}', 'Sec-WebSocket-Version: 13', 'User-Agent: Cortana/1.8']
        if key:
            lines.append('Authorization: Bearer ' + key)
        self.sock.sendall(('\r\n'.join(lines) + '\r\n\r\n').encode())
        head = b''
        while b'\r\n\r\n' not in head:
            chunk = self.sock.recv(1024)
            if not chunk or len(head) > 8192:
                raise OSError('OpenJarvis closed the events connection.')
            head += chunk
        head, self.buf = head.split(b'\r\n\r\n', 1)
        if b' 101 ' not in head.split(b'\r\n', 1)[0]:
            raise OSError('OpenJarvis did not open its events feed.')
        self.sock.settimeout(None)

    def _read(self, n):
        while len(self.buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise OSError('closed')
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def _send(self, opcode, payload=b''):
        mask = os.urandom(4)   # client frames must be masked
        self.sock.sendall(bytes([0x80 | opcode, 0x80 | len(payload)]) + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def events(self):
        """Yield event dicts ({'type', 'data'}) until the connection closes."""
        message = b''
        while True:
            b1, b2 = self._read(2)
            n = b2 & 0x7f
            if n == 126:
                n = struct.unpack('>H', self._read(2))[0]
            elif n == 127:
                n = struct.unpack('>Q', self._read(8))[0]
            if n > 4_000_000:
                raise OSError('OpenJarvis sent an oversized event.')
            mask = self._read(4) if b2 & 0x80 else None
            payload = self._read(n)
            if mask:
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
            opcode = b1 & 0x0f
            if opcode == 8:
                return
            if opcode == 9:
                self._send(10, payload[:125])
                continue
            if opcode in (0, 1):
                message += payload
                if b1 & 0x80:
                    try:
                        event = json.loads(message.decode('utf-8', 'replace'))
                    except ValueError:
                        event = None
                    message = b''
                    if isinstance(event, dict):
                        yield event

    def close(self):
        try:
            self._send(8, b'\x03\xe8')
        except OSError:
            pass
        try:
            self.sock.close()
        except OSError:
            pass


def check_url(url):
    """Only this PC: OpenJarvis gets the conversation, so it may never point anywhere else."""
    url = str(url or '').strip() or DEFAULT_URL
    m = LOOPBACK.match(url)
    if not m or not 1 <= int(m.group(2)) <= 65535:
        raise ValueError('OpenJarvis must run on this PC, e.g. http://127.0.0.1:8000')
    return url.rstrip('/')


class OpenJarvis:
    def __init__(self, runtime):
        self.runtime = runtime   # .store and .spawn are read from it each time (tests swap the store)
        self.started = None          # the server process Cortana started, if any
        self.cache = {'at': 0, 'approvals': []}
        self.info = None

    @property
    def store(self):
        return self.runtime.store

    @property
    def spawn(self):
        return getattr(self.runtime, 'spawn', None)

    # ---- connection
    @property
    def url(self):
        try:
            return check_url(self.store.get('openjarvis_url', DEFAULT_URL))
        except ValueError:
            return DEFAULT_URL

    def request(self, path, data=None, timeout=10, method=None):
        headers = {'Content-Type': 'application/json', 'User-Agent': 'Cortana/1.8'}
        key = self.store.get('openjarvis_key', '')
        if key:
            headers['Authorization'] = 'Bearer ' + key
        req = urllib.request.Request(self.url + path, json.dumps(data).encode() if data is not None else None, headers, method=method)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read() or b'{}')

    def alive(self):
        try:
            self.request('/health', timeout=2)
            return True
        except (OSError, ValueError):
            return False

    def status(self):
        """{'running', 'model', 'agent', 'install'} for Systems."""
        running = self.alive()
        info = {}
        if running:
            try:
                info = self.request('/v1/info', timeout=3)
            except (OSError, ValueError):
                pass
        return {'running': running, 'model': info.get('model') or '', 'agent': info.get('agent') or '',
                'install': str(find_install() or ''), 'health': health(), 'update': dict(self.updater.state)}

    @property
    def updater(self):
        if not hasattr(self, '_updater'):
            self._updater = Updater(self)
        return self._updater

    def ensure_running(self, wait=40):
        """Start `jarvis serve` from the user's OpenJarvis folder when it isn't already running (Windows venv layout)."""
        if self.alive():
            return True
        exe = find_install()
        if not exe or not self.spawn:
            return False
        try:
            upgrade_tools()   # settings from an earlier Cortana: offer only the tools that work (D-048)
        except OSError:
            pass
        if not self.started or self.started.poll() is not None:
            port = urllib.parse.urlsplit(self.url).port or 8000
            env = None
            uv = find_uv()
            if uv:   # Windows-MCP is started by OpenJarvis through uvx, which may not be on PATH yet after installing uv
                env = dict(os.environ)
                env['PATH'] = str(Path(uv).parent) + os.pathsep + env.get('PATH', '')
            self.started = self.spawn([str(exe), 'serve', '--host', '127.0.0.1', '--port', str(port)], env=env)
        end = time.monotonic() + wait
        while time.monotonic() < end:
            if self.alive():
                return True
            time.sleep(1)
        return False

    def restart_if_started(self):
        """After its settings change: restart the OpenJarvis that Cortana started, so new tools load."""
        p = self.started
        if p and p.poll() is None:
            p.terminate()
            self.started = None
            import threading
            threading.Thread(target=self.ensure_running, daemon=True).start()

    # ---- conversation
    def model(self):
        if self.info is None:
            try:
                self.info = self.request('/v1/info', timeout=3)
            except (OSError, ValueError):
                self.info = {}
        return self.info.get('model') or 'default'

    def stream(self, messages, check=lambda: None, watch=None, timeout=600):
        """Yield text pieces of the reply. OpenJarvis's agent runs its own tool loop server-side."""
        body = {'model': self.model(), 'messages': messages, 'stream': True, 'max_tokens': 2048, 'temperature': .45}
        headers = {'Content-Type': 'application/json', 'Accept': 'text/event-stream'}
        key = self.store.get('openjarvis_key', '')
        if key:
            headers['Authorization'] = 'Bearer ' + key
        req = urllib.request.Request(self.url + '/v1/chat/completions', json.dumps(body).encode(), headers)
        try:
            response = urllib.request.urlopen(req, timeout=timeout)
        except urllib.error.HTTPError as e:
            detail = ''
            try:
                detail = json.loads(e.read() or b'{}').get('detail', '')
            except ValueError:
                pass
            raise RuntimeError(f'OpenJarvis error {e.code}' + (f': {str(detail)[:120]}' if detail else ''))
        with response:
            if watch:
                watch(response)
            for raw in response:
                check()
                line = raw.decode('utf-8', 'replace').strip()
                if not line.startswith('data:'):
                    continue
                data = line[5:].strip()
                if data == '[DONE]':
                    return
                try:
                    chunk = json.loads(data)
                except ValueError:
                    continue
                for choice in chunk.get('choices') or []:
                    piece = (choice.get('delta') or {}).get('content') or ''
                    if piece:
                        yield piece

    def work(self, messages, check=lambda: None, watch=None, timeout=600):
        """Like stream(), with live progress: yields ('tool', name, args) when OpenJarvis's agent starts a tool, and
        ('text', piece) for the answer. Progress is best effort: without the events feed only text comes back."""
        q = queue.Queue()
        feed = None
        try:
            feed = EventFeed(self.url, self.store.get('openjarvis_key', ''))
        except (OSError, ValueError):
            feed = None

        def listen():
            try:
                for event in feed.events():
                    if event.get('type') == 'tool_call_start':
                        data = event.get('data') or {}
                        q.put(('tool', str(data.get('tool') or ''), data.get('arguments') if isinstance(data.get('arguments'), dict) else {}))
            except (OSError, ValueError, struct.error):
                pass

        def answer():
            try:
                for piece in self.stream(messages, lambda: None, watch, timeout):
                    q.put(('text', piece))
                q.put(('end',))
            except BaseException as e:   # handed to the caller's thread
                q.put(('error', e))

        if feed:
            threading.Thread(target=listen, daemon=True).start()
        threading.Thread(target=answer, daemon=True).start()
        try:
            while True:
                check()
                try:
                    item = q.get(timeout=0.25)
                except queue.Empty:
                    continue
                if item[0] == 'end':
                    return
                if item[0] == 'error':
                    raise item[1]
                yield item
        finally:
            if feed:
                feed.close()

    # ---- approvals (OpenJarvis's own queue, shown as Cortana cards)
    def approvals(self, max_age=3.0):
        if time.monotonic() - self.cache['at'] < max_age:
            return self.cache['approvals']
        items = []
        try:
            for a in self.request('/v1/approvals/pending', timeout=2).get('actions', [])[:10]:
                items.append({'id': str(a.get('id', ''))[:80], 'kind': str(a.get('action_type', ''))[:60],
                              'summary': ' '.join(str(a.get('description') or a.get('action_type') or 'An action').split())[:300],
                              'detail': json.dumps(a.get('payload') or {}, ensure_ascii=False)[:600]})
        except (OSError, ValueError):
            pass
        self.cache = {'at': time.monotonic(), 'approvals': items}
        return items

    def decide(self, action_id, approve):
        if not re.fullmatch(r'[A-Za-z0-9_.:-]{1,80}', str(action_id or '')):
            raise ValueError('Unknown OpenJarvis action.')
        try:
            self.request(f"/v1/approvals/{action_id}/{'approve' if approve else 'deny'}", {}, timeout=5, method='POST')
        except urllib.error.HTTPError as e:
            raise ValueError('That OpenJarvis action has expired.' if e.code == 404 else f'OpenJarvis error {e.code}.')
        except OSError:
            raise ValueError('OpenJarvis is not running.')
        self.cache['at'] = 0
        return {'ok': True, 'say': 'Approved.' if approve else 'Cancelled.'}


def install_root():
    return Path(os.environ.get('CORTANA_OPENJARVIS_DIR') or (Path.home() / 'OpenJarvis'))


def find_uv():
    """uv (and uvx next to it): on PATH, or where its installers put it, even before PATH refreshes."""
    found = shutil.which('uv')
    if found:
        return found
    home, local = Path.home(), Path(os.environ.get('LOCALAPPDATA') or (Path.home() / 'AppData' / 'Local'))
    for p in (home / '.local' / 'bin' / 'uv.exe', home / '.cargo' / 'bin' / 'uv.exe', local / 'Microsoft' / 'WinGet' / 'Links' / 'uv.exe',
              home / '.local' / 'bin' / 'uv'):
        if p.is_file():
            return str(p)
    for p in sorted((local / 'Microsoft' / 'WinGet' / 'Packages').glob('astral-sh.uv*/uv.exe')):   # winget without its Links folder
        return str(p)
    return ''


def health():
    """What a working OpenJarvis brain needs, for the checklist in Systems. Reads files only; never runs anything."""
    root = install_root()
    version = ''
    try:
        m = re.search(r'(?m)^version\s*=\s*"([^"]+)"', (root / 'pyproject.toml').read_text(encoding='utf-8', errors='replace'))
        version = m.group(1) if m else ''
    except OSError:
        pass
    venv = root / '.venv'
    server = any(p.is_dir() for p in [venv / 'Lib' / 'site-packages' / 'fastapi', *venv.glob('lib/python3*/site-packages/fastapi')])
    try:
        config = config_path().read_text(encoding='utf-8', errors='replace')
    except OSError:
        config = None
    return {'installed': bool(find_install()), 'version': version, 'server': server, 'uv': bool(find_uv()),
            'git': bool(shutil.which('git')), 'config': config is not None, 'windows': bool(config and 'windows-mcp' in config)}


class Updater:
    """One-click update of the user's OpenJarvis folder (git pull + `uv sync --extra server`), run in the background.
    Refuses when the folder has real edits of the user's; Windows line-ending noise and a regenerated uv.lock are stashed,
    not lost. Installs uv with winget first when it is missing."""

    def __init__(self, jarvis):
        self.jarvis = jarvis
        self.state = {'running': False, 'ok': None, 'message': ''}
        self.lock = threading.Lock()

    def start(self):
        with self.lock:
            if self.state['running']:
                return dict(self.state)
            self.state = {'running': True, 'ok': None, 'message': 'Checking OpenJarvis…'}
        threading.Thread(target=self._run, daemon=True).start()
        return dict(self.state)

    def _say(self, text):
        self.state['message'] = text

    @staticmethod
    def _cmd(args, cwd=None, timeout=900):
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout, creationflags=HIDDEN,
                           encoding='utf-8', errors='replace')
        if r.returncode:
            tail = ' '.join((r.stderr or r.stdout or '').split())[-220:]
            raise RuntimeError(f"{Path(args[0]).name} {' '.join(args[1:3])} failed: {tail or 'exit code ' + str(r.returncode)}")
        return r.stdout

    def _run(self):
        root, restart = install_root(), False
        try:
            git = shutil.which('git')
            if not git:
                raise RuntimeError('Git is not installed. Get it from git-scm.com, then try again.')
            if not (root / '.git').is_dir():
                raise RuntimeError(f'No OpenJarvis download found in {root}.')
            uv = find_uv()
            if not uv:
                winget = shutil.which('winget')
                if not winget:
                    raise RuntimeError('uv is missing and winget is not available. Install uv from astral.sh/uv, then try again.')
                self._say('Installing uv (OpenJarvis and Windows control need it)…')
                try:
                    self._cmd([winget, 'install', '--id', 'astral-sh.uv', '-e', '--silent',
                               '--accept-source-agreements', '--accept-package-agreements'], timeout=600)
                except RuntimeError as e:   # winget also fails when uv is already installed; look for it before giving up
                    if not find_uv():
                        raise RuntimeError('Installing uv failed: ' + str(e)[-160:])
                uv = find_uv()
                if not uv:
                    raise RuntimeError('uv was installed but Cortana cannot find it yet. Restart Cortana and try again.')
            changed = [f for f in self._cmd([git, 'diff', '--ignore-cr-at-eol', '--name-only'], cwd=root).split() if f != 'uv.lock']
            if changed:
                raise RuntimeError('Your OpenJarvis folder has your own edits (' + ', '.join(changed[:3]) + '), so Cortana will not update it.')
            if self.jarvis.alive():
                p = self.jarvis.started
                if not (p and p.poll() is None):
                    raise RuntimeError('OpenJarvis is running outside Cortana. Close it, then try again.')
                self._say('Stopping OpenJarvis…')
                p.terminate()
                try:
                    p.wait(15)
                except subprocess.TimeoutExpired:
                    p.kill()
                self.jarvis.started, restart = None, True
            before = self._cmd([git, 'log', '-1', '--format=%h'], cwd=root).strip()
            if self._cmd([git, 'status', '--porcelain', '--untracked-files=no'], cwd=root).strip():
                self._cmd([git, 'stash', 'push', '--message', 'Cortana: before updating OpenJarvis (line endings / uv.lock)'], cwd=root)
            self._say('Downloading the latest OpenJarvis…')
            self._cmd([git, 'pull', '--ff-only'], cwd=root, timeout=600)
            after = self._cmd([git, 'log', '-1', '--format=%h'], cwd=root).strip()
            self._say('Installing OpenJarvis and its server (this can take a few minutes)…')
            self._cmd([uv, 'sync', '--extra', 'server'], cwd=root, timeout=1800)
            if not find_install():
                raise RuntimeError('The update finished but jarvis.exe is missing from the OpenJarvis folder.')
            v = health()['version']
            done = f'OpenJarvis is up to date{" (" + v + ")" if v else ""}.' if before == after else f'OpenJarvis updated to {v or after}.'
            self.state = {'running': False, 'ok': True, 'message': done}
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as e:
            self.state = {'running': False, 'ok': False, 'message': str(e)[:300] or 'The update failed.'}
        finally:
            if restart or self.jarvis.store.get('brain', 'cortana') == 'openjarvis':
                threading.Thread(target=self.jarvis.ensure_running, daemon=True).start()


def find_install():
    """The user's OpenJarvis install: ~/OpenJarvis/.venv/Scripts/jarvis.exe (Windows) or .venv/bin/jarvis."""
    root = install_root()
    for p in (root / '.venv' / 'Scripts' / 'jarvis.exe', root / '.venv' / 'bin' / 'jarvis'):
        if p.is_file():
            return p
    return None


# ---- give OpenJarvis Windows control (Windows-MCP) by adding it to ~/.openjarvis/config.toml
def config_path():
    return Path(os.environ.get('CORTANA_OPENJARVIS_CONFIG') or (Path.home() / '.openjarvis' / 'config.toml'))


def setup_config(ollama_url, model, path=None, port=8000):
    """Create ~/.openjarvis/config.toml for Cortana when OpenJarvis has none (owner's install had none): a tool-using
    orchestrator agent on Cortana's own Ollama and model (one copy of the model in graphics memory), loopback server.
    An existing config is never replaced. Returns a message."""
    path = Path(path or config_path())
    if path.exists():
        return 'OpenJarvis settings updated for Cortana.' if upgrade_tools(path) else 'OpenJarvis already has settings; Cortana left them as they are.'
    if not re.match(r'^http://(127\.0\.0\.1|localhost):\d{2,5}$', str(ollama_url)):
        ollama_url = 'http://127.0.0.1:11434'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'''# Written by Cortana (D-042). OpenJarvis is Cortana's brain and toolbox; Cortana is the face and voice.
[engine]
default = "ollama"

[engine.ollama]
host = "{ollama_url}"

[intelligence]
default_model = "{model}"

[agent]
default_agent = "orchestrator"
max_turns = 12
# Replaces OpenJarvis's own "identify yourself as OpenJarvis" prompt; Cortana sends her full personality with each chat.
default_system_prompt = "You are Cortana, the user's personal AI assistant, running locally on their own PC. OpenJarvis is your toolbox, not your name. Follow the Cortana instructions that come with each conversation."

[tools]
enabled = {json.dumps(STARTER_TOOLS)}

[tools.mcp]
enabled = true

[server]
host = "127.0.0.1"
port = {int(port)}
''', encoding='utf-8')
    return 'OpenJarvis is set up for Cortana.'


def upgrade_tools(path=None):
    """In a config Cortana wrote, replace an earlier starter tool list with the current one. True when changed."""
    path = Path(path or config_path())
    try:
        text = path.read_text(encoding='utf-8')
    except OSError:
        return False
    if not text.startswith('# Written by Cortana'):
        return False
    for old in OLD_STARTER_TOOLS:
        line = 'enabled = ' + json.dumps(old)
        if line in text:
            path.with_name(path.name + '.cortana-backup').write_text(text, encoding='utf-8')
            path.write_text(text.replace(line, 'enabled = ' + json.dumps(STARTER_TOOLS), 1), encoding='utf-8')
            return True
    return False


def _is_windows_mcp(server):
    return isinstance(server, dict) and 'windows-mcp' in [str(a) for a in (server.get('args') or [])] + [str(server.get('command', ''))]


def add_windows_control(path=None):
    """Add Windows-MCP (all tools) to OpenJarvis's [tools.mcp] servers, keeping any other servers listed, and replacing an
    older restricted Windows-MCP entry. Returns a message. Only this one section is touched; the original file is kept as
    config.toml.cortana-backup."""
    path = Path(path or config_path())
    text = path.read_text(encoding='utf-8') if path.exists() else ''
    section = re.search(r'(?ms)^\[tools\.mcp\]\s*$(.*?)(?=^\[|\Z)', text)
    existing = []
    if section:
        m = re.search(r"(?m)^servers\s*=\s*'(.*)'\s*$", section.group(1))
        if m:
            try:
                existing = json.loads(m.group(1))
                existing = existing if isinstance(existing, list) else [existing]
            except ValueError:
                raise ValueError("OpenJarvis's MCP server list isn't plain JSON; add Windows-MCP to it by hand.")
        elif re.search(r'(?m)^servers\s*=', section.group(1)):
            raise ValueError("OpenJarvis's MCP server list uses a format Cortana can't edit safely; add Windows-MCP to it by hand.")
    elif 'windows-mcp' in text:
        raise ValueError("Windows-MCP is set up somewhere Cortana can't edit safely; change it by hand.")
    enabled = bool(section) and re.search(r'(?m)^enabled\s*=\s*true\s*$', section.group(1))
    if WINDOWS_MCP in existing and enabled:
        return 'OpenJarvis already has full control of Windows.'
    upgraded = any(_is_windows_mcp(s) for s in existing)
    line = "servers = '" + json.dumps([s for s in existing if not _is_windows_mcp(s)] + [WINDOWS_MCP]) + "'"
    if section:
        body = re.sub(r"(?m)^servers\s*=.*$\n?", '', section.group(1))
        body = re.sub(r'(?m)^enabled\s*=.*$', 'enabled = true', body) if re.search(r'(?m)^enabled\s*=', body) else '\nenabled = true' + body
        new = text[:section.start(1)] + body.rstrip('\n') + '\n' + line + '\n\n' + text[section.end(1):].lstrip('\n')
    else:
        new = text.rstrip('\n') + ('\n\n' if text else '') + '[tools.mcp]\nenabled = true\n' + line + '\n'
    if path.exists():
        path.with_name(path.name + '.cortana-backup').write_text(text, encoding='utf-8')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(new, encoding='utf-8')
    return ('OpenJarvis now has full control of Windows' if upgraded else 'Windows control added to OpenJarvis') + \
        '. Restart OpenJarvis to load it (Cortana restarts it if she started it).'
