#!/usr/bin/env python3
"""Builds the Loglight docs site (static HTML) into ../site.

Run from anywhere:  python3 tools/build_site.py
Hosted on GitHub Pages by .github/workflows/pages.yml, which publishes the "site" folder on every push to main.
If the address changes (custom domain), update BASE_URL and BASE_PATH.
"""
import html
import re
import os
from datetime import date

BASE_URL = "https://javageeks.github.io/loglight-support"
# Path the site is served under ("" at a domain root). Internal links are written as "/x/" and prefixed with this.
BASE_PATH = "/loglight-support"
MARKETPLACE = "https://plugins.jetbrains.com/plugin/36663-loglight--log-file-viewer"
ISSUES = "https://github.com/javageeks/loglight-support/issues"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
TODAY = date.today().isoformat()

e = html.escape

# ---------------------------------------------------------------- formats
# Each: slug, name, title (SEO), intro, sample (exact lines Loglight detects), fields, notes (list of html),
# setup (html or None). Samples are taken from the plugin's own test files.
FORMATS = [
    dict(
        slug="spring-boot", shown="Spring Boot", name="Spring Boot",
        title="Spring Boot log viewer for IntelliJ IDEA",
        intro="Spring Boot's default log layout (Spring Boot 3.x console and file output) is detected with no setup.",
        sample="""2026-11-28T10:15:30.123+05:30  INFO 48213 --- [demo] [           main] c.e.demo.DemoApplication : Starting DemoApplication using Java 21
2026-11-28T10:15:31.002+05:30  WARN 48213 --- [demo] [           main] o.h.e.j.e.i.JdbcEnvironmentInitiator : HHH000342: Could not obtain connection
2026-11-28T10:15:32.450+05:30 ERROR 48213 --- [demo] [nio-8080-exec-1] o.a.c.c.C.[.[.[/].[dispatcherServlet] : Servlet.service() threw exception
java.lang.IllegalStateException: Order 42 not found
	at com.example.demo.OrderService.load(OrderService.java:57)
	at com.example.demo.OrderController.get(OrderController.java:31)""",
        fields="time, level, process id, application name and thread, logger, message",
        notes=[
            "The Spring Boot banner at the top of the file doesn't confuse detection.",
            "Java stack traces fold after the first frames. Ctrl+click (Cmd+click on macOS) a frame such as <code>OrderService.java:57</code> to open that line.",
            "Console output saved with ANSI colours (for example from <code>spring.output.ansi.enabled=always</code>) shows the colours, not the escape codes.",
            "To write a log file, set <code>logging.file.name=app.log</code> in <code>application.properties</code>.",
        ],
    ),
    dict(
        slug="logback-log4j", shown="Logback / Log4j", name="Logback and Log4j",
        title="Logback and Log4j 2 log viewer for IntelliJ IDEA",
        intro="The default Logback pattern, the common Log4j 2 pattern and their dated variants are detected with no setup.",
        sample="""10:15:30.123 [main] INFO  com.example.App - Application starting
10:15:30.456 [main] DEBUG com.example.db.Pool - Opening pool size=10
10:15:31.789 [worker-1] ERROR com.example.Job - Job failed
java.lang.RuntimeException: boom
	at com.example.Job.run(Job.java:12)
10:15:32.001 [main] WARN  com.example.App - Slow start""",
        fields="time, thread, level, logger, message",
        notes=[
            "Also detected: <code>2026-11-28 10:15:30,123 [main] ERROR com.example.Foo - message</code> and <code>2026-11-28 10:15:30,123 ERROR [main] com.example.Foo: message</code>.",
            "These match Logback's <code>%d{HH:mm:ss.SSS} [%thread] %-5level %logger{36} - %msg%n</code> and Log4j 2's <code>%d{HH:mm:ss.SSS} [%t] %-5level %logger{36} - %msg%n</code>.",
            "Using a different pattern? Add it as a <a href=\"/formats/custom/\">custom format</a>; it takes about a minute with the live tester.",
        ],
    ),
    dict(
        slug="java-util-logging", shown="java.util.logging", name="java.util.logging",
        title="java.util.logging (JUL) log viewer for IntelliJ IDEA",
        intro="The default <code>SimpleFormatter</code> output of java.util.logging is detected with no setup.",
        sample="""Nov 28, 2026 10:15:30 AM com.example.App main
INFO: Application starting
Nov 28, 2026 10:15:31 AM com.example.Job run
SEVERE: Job failed
Nov 28, 2026 10:15:32 AM com.example.App main
WARNING: Slow start""",
        fields="time, logger and method (first line), level and message (second line)",
        notes=[
            "SEVERE is shown as an error, WARNING as a warning, and CONFIG/FINE/FINER/FINEST step back like DEBUG.",
            "Each record's two lines count as one entry (from 0.3.2): one row in the Table tab, one count in the bar, and Copy Error for AI copies both lines with the stack trace.",
        ],
    ),
    dict(
        slug="tomcat", shown="Tomcat (catalina.out)", name="Tomcat catalina.out",
        title="Tomcat catalina.out log viewer for IntelliJ IDEA",
        intro="Tomcat's default <code>catalina.out</code> layout is detected with no setup (from 0.3.2), and <code>catalina.out</code> opens in Loglight directly.",
        sample="""10-Dec-2026 09:12:01.512 INFO [main] org.apache.catalina.startup.VersionLoggerListener.log Server version name:   Apache Tomcat/10.1.34
10-Dec-2026 09:12:03.877 SEVERE [main] org.apache.catalina.core.StandardContext.startInternal One or more listeners failed to start
10-Dec-2026 09:12:03.880 WARNING [main] org.apache.catalina.loader.WebappClassLoaderBase.clearReferencesThreads The web application [shop] appears to have started a thread named [pool-2] but has failed to stop it""",
        fields="time, level, thread, logger, message",
        notes=[
            "SEVERE is shown as an error and WARNING as a warning.",
            "Rotated Tomcat logs such as <code>catalina.2026-12-10.log</code> end in .log and open in Loglight as well.",
        ],
    ),
    dict(
        slug="python", shown="Python logging", name="Python logging",
        title="Python log viewer for PyCharm and IntelliJ IDEA",
        intro="The common layouts of Python's <code>logging</code> module, including the <code>basicConfig()</code> default, are detected with no setup.",
        sample="""2026-11-28 10:15:30,123 - app.main - INFO - Starting
2026-11-28 10:15:31,456 - app.jobs - ERROR - Job failed
Traceback (most recent call last):
  File "/srv/app/jobs.py", line 42, in run
    result = compute(x)
  File "/srv/app/compute.py", line 7, in compute""",
        fields="time, logger, level, message",
        notes=[
            "Detected layouts: <code>%(asctime)s - %(name)s - %(levelname)s - %(message)s</code>, <code>%(asctime)s %(levelname)s %(name)s: %(message)s</code> and the default <code>%(levelname)s:%(name)s:%(message)s</code>.",
            "Tracebacks fold, and Ctrl+click on a <code>File \"...\", line N</code> frame opens that line when the file is in your project.",
            "Django and Flask logs use the same module, so they work when they use one of these layouts.",
        ],
    ),
    dict(
        slug="laravel-monolog", shown="Laravel / Monolog", name="Laravel and Monolog",
        title="Laravel log viewer for PhpStorm (laravel.log)",
        intro="Laravel's <code>storage/logs/laravel.log</code> and other Monolog line-formatter logs are detected with no setup.",
        sample="""[2026-11-28 10:15:30] local.INFO: User logged in {"id":5}
[2026-11-28 10:15:31] local.ERROR: SQLSTATE[HY000] Connection refused {"exception":"[object] (PDOException(code: 2002))"}
#0 /var/www/app/vendor/laravel/framework/src/Illuminate/Database/Connector.php(70): PDO->__construct()
#1 /var/www/app/app/Http/Controllers/UserController.php(23): DB::select()
[2026-11-28 10:15:32] local.WARNING: Cache miss""",
        fields="time, channel (environment), level, message",
        notes=[
            "All Monolog levels are recognised: DEBUG, INFO, NOTICE, WARNING, ERROR, CRITICAL, ALERT, EMERGENCY.",
            "PHP frames such as <code>UserController.php(23)</code> are clickable and open the file in your project.",
        ],
    ),
    dict(
        slug="rails", shown="Ruby / Rails", name="Ruby on Rails",
        title="Ruby on Rails log viewer for RubyMine",
        intro="The default Ruby <code>Logger</code> format used by Rails is detected with no setup.",
        sample="""I, [2026-11-28T10:15:30.123456 #12345]  INFO -- app: Started GET "/orders/42"
W, [2026-11-28T10:15:31.002000 #12345]  WARN -- app: Slow query (900ms)
E, [2026-11-28T10:15:32.450000 #12345] ERROR -- app: ActiveRecord::RecordNotFound""",
        fields="time, process id, level, program name, message",
        notes=[
            "Rails' default development log (plain request lines without the prefix) falls back to generic highlighting: timestamps and level words are still coloured.",
        ],
    ),
    dict(
        slug="android-logcat", shown="Android logcat", name="Android logcat",
        title="Android logcat file viewer for Android Studio",
        intro="Saved logcat output in the default <code>threadtime</code> format is detected with no setup.",
        sample="""11-28 10:15:30.123  1234  5678 I ActivityManager: Start proc 1234:com.example.app
11-28 10:15:31.456  1234  5678 W OkHttp  : Slow response 2300ms
11-28 10:15:32.789  1234  5678 E AndroidRuntime: FATAL EXCEPTION: main""",
        fields="time, process and thread ids, priority (V, D, I, W, E, F, A), tag, message",
        notes=[
            "Save a log with <code>adb logcat -v threadtime -d &gt; device.log</code> and open it in the IDE.",
        ],
    ),
    dict(
        slug="nginx-error", shown="nginx error log", name="nginx error log",
        title="nginx error.log viewer for JetBrains IDEs",
        intro="nginx's <code>error.log</code> format is detected with no setup.",
        sample="""2026/11/28 10:15:30 [notice] 1#1: start worker processes
2026/11/28 10:15:31 [error] 31#31: *7 connect() failed (111: Connection refused) while connecting to upstream
2026/11/28 10:15:32 [warn] 31#31: *9 an upstream response is buffered to a temporary file""",
        fields="time, level (debug to emerg), process#thread, message",
        notes=["crit, alert and emerg are shown as errors."],
    ),
    dict(
        slug="access-log", shown="Apache / nginx access log", name="Apache and nginx access logs",
        title="Apache and nginx access log viewer for JetBrains IDEs",
        intro="Access logs in the Common and Combined Log Formats (the Apache and nginx defaults) are detected with no setup.",
        sample="""127.0.0.1 - - [28/Nov/2026:10:15:30 +0530] "GET / HTTP/1.1" 200 612 "-" "curl/8.5"
127.0.0.1 - - [28/Nov/2026:10:15:31 +0530] "GET /missing HTTP/1.1" 404 153 "-" "curl/8.5"
127.0.0.1 - - [28/Nov/2026:10:15:32 +0530] "POST /api HTTP/1.1" 502 157 "-" "curl/8.5\"""",
        fields="client address, time, request line, status, the rest of the line",
        notes=[
            "Access logs have no level, so Loglight uses the status code: 5xx counts as an error and 4xx as a warning. The banner counts and Next/Previous Problem then take you straight to failed requests.",
            "Access logs usually end in <code>.log</code>; for other names see <a href=\"/getting-started/#other-files\">opening other files</a>.",
        ],
    ),
    dict(
        slug="logfmt", shown="logfmt (Go, logrus, slog)", name="logfmt (Go, logrus, slog)",
        title="logfmt log viewer for GoLand (logrus, slog)",
        intro="key=value logs from Go's <code>log/slog</code> text handler, logrus and other logfmt writers are detected with no setup.",
        sample="""time="2026-11-28T10:15:30Z" level=info msg="starting server" port=8080
time="2026-11-28T10:15:31Z" level=error msg="db unreachable" err="dial tcp: refused"
time=2026-11-28T10:15:32Z level=WARN msg="slow query" ms=900""",
        fields="time (<code>time</code> or <code>ts</code>), level (<code>level</code> or <code>lvl</code>), message and the remaining keys",
        notes=[
            "The line must start with <code>time=</code> or <code>ts=</code>, followed by <code>level=</code> or <code>lvl=</code>. That's the default for slog's <code>TextHandler</code> and logrus' text formatter when writing to a file.",
            "Go panic frames such as <code>/home/u/app/main.go:42 +0x1d</code> are clickable.",
        ],
    ),
    dict(
        slug="syslog", shown="syslog", name="syslog",
        title="syslog viewer for JetBrains IDEs",
        intro="Classic BSD syslog lines, as in <code>/var/log/syslog</code> and <code>/var/log/messages</code>, are detected with no setup.",
        sample="""Nov 28 10:15:30 web-1 sshd[812]: Accepted publickey for deploy from 10.0.0.5
Nov 28 10:15:31 web-1 app[1204]: ERROR payment failed for order 42
Nov 28 10:15:32 web-1 kernel: [ 1234.5678] eth0: link down""",
        fields="time, host, program and pid, message",
        notes=[
            "syslog lines carry no level field, so Loglight looks for level words in the message (ERROR, WARN, <code>[error]</code>, <code>level=warn</code> and similar).",
            "Rotated files such as <code>syslog.1</code> need to be opened as a log; see <a href=\"/getting-started/#other-files\">opening other files</a>.",
        ],
    ),
    dict(
        slug="json-lines", shown="JSON lines", name="JSON lines",
        title="JSON log viewer for IntelliJ IDEA (Logstash, ECS, pino, bunyan)",
        intro="One-JSON-object-per-line logs from Logstash encoder, Elastic Common Schema (ECS), pino, bunyan, Serilog compact JSON and similar writers are detected with no setup.",
        sample="""{"@timestamp":"2026-11-28T10:15:30.123Z","level":"INFO","logger_name":"com.example.App","thread_name":"main","message":"Starting"}
{"@timestamp":"2026-11-28T10:15:31.456Z","level":"ERROR","logger_name":"com.example.Job","thread_name":"w-1","message":"Job failed"}
{"@timestamp":"2026-11-28T10:15:32.789Z","log":{"level":"warn","logger":"app"},"message":"Slow start"}""",
        fields="time, level, logger, thread and message from the usual key names, plus every other field",
        notes=[
            "Recognised keys: time <code>@timestamp</code>, <code>timestamp</code>, <code>time</code>, <code>ts</code>, <code>@t</code>; level <code>level</code>, <code>lvl</code>, <code>severity</code>, <code>log.level</code>, <code>levelname</code>, <code>@l</code>; message <code>message</code>, <code>msg</code>, <code>@m</code>, <code>@mt</code>, <code>event</code>; logger <code>logger</code>, <code>logger_name</code>, <code>log.logger</code>, <code>name</code>; thread <code>thread</code>, <code>thread_name</code>.",
            "Nested objects one or two levels deep become dotted keys, so ECS <code>{\"log\":{\"level\":\"warn\"}}</code> is read as <code>log.level</code>.",
            "In the Table tab every other JSON field gets its own column, which you can sort.",
        ],
    ),
]

EXTRA_FORMAT_PAGES = [
    ("custom", "Your own format"),
    ("log-exports", "Kibana, Datadog, Splunk and CloudWatch exports"),
]

# ---------------------------------------------------------------- layout
CSS = """
:root{--fg:#1f2328;--muted:#59636e;--bg:#fff;--soft:#f6f8fa;--line:#d8dee4;--accent:#c2410c;--accent-2:#ea580c;--code:#f3f4f6;--err:#cf222e;--warn:#9a6700;--hero:#16191d;--hero-fg:#f0f3f6;--hero-muted:#a8b1bb;--shadow:0 1px 2px rgba(0,0,0,.06),0 12px 32px rgba(0,0,0,.12)}
@media (prefers-color-scheme:dark){:root{--fg:#e6edf3;--muted:#9198a1;--bg:#0d1117;--soft:#151b23;--line:#2b323b;--accent:#fb923c;--accent-2:#fdba74;--code:#161b22;--err:#ff7b72;--warn:#d29922;--hero:#080b0f;--shadow:0 1px 2px rgba(0,0,0,.4),0 12px 32px rgba(0,0,0,.5)}}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{min-height:100vh;display:flex;flex-direction:column;margin:0;font:16px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:var(--fg);background:var(--bg);overflow-x:hidden;-webkit-font-smoothing:antialiased}
a{color:var(--accent)}
img{max-width:100%;height:auto}

header{position:sticky;top:0;z-index:10;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:saturate(1.6) blur(10px);border-bottom:1px solid var(--line)}
header .in,main,footer .in{max-width:820px;margin:0 auto;padding:0 20px}
header .in{max-width:1160px;display:flex;flex-wrap:wrap;gap:6px 20px;align-items:center;min-height:60px}
header .brand{display:flex;align-items:center;gap:9px;font-weight:700;font-size:19px;color:var(--fg);text-decoration:none;margin-right:auto}
header nav{display:flex;flex-wrap:wrap;align-items:center;gap:4px 20px}
header nav a{color:var(--muted);text-decoration:none;font-size:15px}
header nav a:hover{color:var(--fg)}
header nav a.nav-cta{color:#fff;background:var(--accent);padding:6px 14px;border-radius:999px;font-weight:600}
@media (prefers-color-scheme:dark){header nav a.nav-cta{color:#111}}
header nav a.nav-cta:hover{color:#fff;filter:brightness(1.08)}

main{flex:1;width:100%;padding-top:32px;padding-bottom:56px}
pre .l-err{color:var(--err);font-weight:600}pre .l-warn{color:var(--warn);font-weight:600}pre .l-info{color:#1a7f37}pre .l-dim{color:var(--muted)}
@media (prefers-color-scheme:dark){pre .l-info{color:#3fb950}}
h1{font-size:34px;line-height:1.2;letter-spacing:-.02em;margin:0 0 14px}
h2{font-size:24px;line-height:1.3;letter-spacing:-.01em;margin:44px 0 12px}
h3{font-size:18px;margin:0 0 6px}
p.lead{font-size:19px;color:var(--muted);margin-top:0}
code{font:14px/1.5 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;background:var(--code);padding:1px 5px;border-radius:4px}
pre{background:var(--code);border:1px solid var(--line);border-radius:8px;padding:12px 14px;overflow-x:auto}
pre code{background:none;padding:0;font-size:13px;white-space:pre}
.btn{display:inline-block;background:var(--accent);color:#fff;padding:11px 20px;border-radius:8px;text-decoration:none;font-weight:600;border:1px solid transparent}
.btn:hover{filter:brightness(1.08)}
.btn.ghost{background:transparent;color:inherit;border-color:currentColor;opacity:.9}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px;padding:0;list-style:none}
.grid li a{display:block;height:100%;border:1px solid var(--line);border-radius:8px;padding:11px 14px;text-decoration:none;color:var(--fg);background:var(--bg);transition:border-color .15s,transform .15s}
.grid li a:hover{border-color:var(--accent);transform:translateY(-1px)}
.grid li small{display:block;color:var(--muted)}
.note{border-left:3px solid var(--accent);padding:4px 12px;color:var(--muted)}
table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}
td:first-child{font-weight:600;white-space:nowrap;width:1%}
@media (max-width:600px){td:first-child{white-space:normal}}

/* full-width bands and wide blocks inside the narrow column */
.band{margin-left:calc(50% - 50vw);margin-right:calc(50% - 50vw);padding:56px 20px}
.band>.in{max-width:1160px;margin:0 auto}
.band.soft{background:var(--soft);border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.wide{width:min(1160px,100vw - 40px);margin-left:50%;transform:translateX(-50%)}
.center{text-align:center}
.section-lead{color:var(--muted);font-size:17px;max-width:640px;margin:0 auto 28px}

/* hero */
.hero{background:radial-gradient(1200px 500px at 50% -10%,rgba(234,88,12,.28),transparent 60%),var(--hero);color:var(--hero-fg);margin-top:-32px;padding-top:64px;padding-bottom:64px}
.hero h1{font-size:clamp(32px,5vw,52px);max-width:820px;margin:0 auto 16px;text-align:center}
.hero .lead{color:var(--hero-muted);max-width:720px;margin:0 auto 26px;text-align:center}
.hero .eyebrow{text-align:center;color:#fdba74;font-weight:600;font-size:14px;letter-spacing:.04em;text-transform:uppercase;margin:0 0 14px}
.hero .cta{display:flex;flex-wrap:wrap;justify-content:center;gap:12px;margin:0 0 40px}
.hero .cta .btn{color:#fff}
.hero .cta .btn.ghost{color:var(--hero-fg)}
.hero .small{color:var(--hero-muted);font-size:14px;text-align:center;margin:-26px 0 40px}
.hero .small b{color:var(--hero-fg)}
.hero code{background:rgba(255,255,255,.12);color:var(--hero-fg)}

/* slideshow */
.slides{position:relative;max-width:1100px;margin:0 auto}
.slides .track{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;scroll-behavior:smooth;border-radius:12px;box-shadow:var(--shadow);scrollbar-width:none;background:#1f2328}
.slides .track::-webkit-scrollbar{display:none}
.slides figure{flex:0 0 100%;margin:0;scroll-snap-align:center}
.slides figure img{display:block;width:100%;height:auto}
.slides .nav{position:absolute;top:50%;transform:translateY(-50%);width:44px;height:44px;border-radius:50%;border:0;background:rgba(17,20,24,.72);color:#fff;font-size:24px;line-height:44px;cursor:pointer;display:flex;align-items:center;justify-content:center}
.slides .nav:hover{background:var(--accent)}
.slides .prev{left:12px}.slides .next{right:12px}
.slides .dots{display:flex;justify-content:center;gap:8px;margin-top:18px}
.slides .dots button{width:10px;height:10px;border-radius:50%;border:0;padding:0;background:rgba(255,255,255,.3);cursor:pointer}
.slides .dots button[aria-current="true"]{background:#fb923c;width:28px;border-radius:5px}
.slides.light .dots button{background:var(--line)}
.slides.light .dots button[aria-current="true"]{background:var(--accent)}
@media (max-width:640px){.slides .nav{display:none}}

/* feature tiles */
.tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
@media (max-width:900px){.tiles{grid-template-columns:repeat(2,1fr)}}
@media (max-width:600px){.tiles{grid-template-columns:1fr}}
.tile{background:var(--bg);border:1px solid var(--line);border-radius:12px;padding:20px 20px 16px}
.tile .ico{width:38px;height:38px;border-radius:10px;background:rgba(234,88,12,.12);color:var(--accent);display:flex;align-items:center;justify-content:center;margin-bottom:12px}
.tile p{margin:0;color:var(--muted);font-size:15px}

/* video */
.video{display:block;position:relative;max-width:960px;margin:0 auto;border-radius:12px;overflow:hidden;box-shadow:var(--shadow)}
.video img{display:block;width:100%;height:auto;transition:transform .3s}
.video:hover img{transform:scale(1.015)}

/* screenshot figures */
.shot{margin:22px 0}
.shot img{display:block;width:100%;border-radius:10px;border:1px solid var(--line);box-shadow:var(--shadow)}

/* features: text beside image */
.frow{display:grid;grid-template-columns:minmax(260px,1fr) minmax(0,1.6fr);gap:40px;align-items:center;padding:34px 0;border-bottom:1px solid var(--line)}
.frow:last-child{border-bottom:0}
.frow.flip{grid-template-columns:minmax(0,1.6fr) minmax(260px,1fr)}
.frow.flip .txt{order:2}
.frow h2{margin:0 0 10px}
.frow p{color:var(--muted);margin:0 0 10px}
.frow ul{margin:0;padding-left:20px;color:var(--muted)}
.frow .shot{margin:0}
@media (max-width:860px){.frow,.frow.flip{grid-template-columns:1fr;gap:18px}.frow.flip .txt{order:0}}

.steps{counter-reset:s;list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px}
.steps li{counter-increment:s;border:1px solid var(--line);border-radius:12px;padding:16px 18px;background:var(--bg)}
.steps li::before{content:counter(s);display:flex;width:28px;height:28px;border-radius:50%;background:var(--accent);color:#fff;font-weight:700;align-items:center;justify-content:center;margin-bottom:8px}

footer{border-top:1px solid var(--line);color:var(--muted);font-size:14px;background:var(--soft)}
footer .in{max-width:1160px;padding-top:20px;padding-bottom:28px}
@media (max-width:600px){header nav a:nth-child(4),header nav a:nth-child(5){display:none}header nav{gap:4px 14px}h1{font-size:28px}.band{padding:40px 16px}.hero{padding-top:44px}}
@media (prefers-reduced-motion:reduce){html,.slides .track{scroll-behavior:auto}.video img,.grid li a{transition:none}}
"""

NAV = [("/getting-started/", "Getting started"), ("/formats/", "Formats"), ("/features/", "Features"),
       ("/privacy/", "Privacy"), (ISSUES, "Issues")]


# Changes whenever the CSS changes, so browsers never pair new pages with a cached old stylesheet.
CSS_VERSION = __import__("hashlib").sha1(CSS.encode()).hexdigest()[:8]


def page(path, title, description, body, script=""):
    """path like '/formats/python/' ; writes site/formats/python/index.html"""
    nav = "".join(f'<a href="{h}">{e(t)}</a>' for h, t in NAV)
    if script:
        script = f"<script>{script}</script>\n"
    full_title = title if title.startswith("Loglight") else f"{title} | Loglight"
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full_title)}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{BASE_URL}{path}">
<link rel="stylesheet" href="/style.css?v={CSS_VERSION}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Loglight">
<meta property="og:title" content="{e(full_title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{BASE_URL}{path}">
<meta property="og:image" content="{BASE_URL}/img/social-card.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Loglight: readable log files in your JetBrains IDE">
<meta name="twitter:card" content="summary_large_image">
</head>
<body>
<header><div class="in"><a class="brand" href="/"><img src="/favicon.svg" width="26" height="26" alt="">Loglight</a><nav>{nav}<a class="nav-cta" href="{MARKETPLACE}">Install</a></nav></div></header>
<main>
{body}
</main>
<footer><div class="in">Loglight is a log file viewer plugin for JetBrains IDEs by javageeks.
<a href="{MARKETPLACE}">Install from JetBrains Marketplace</a> · <a href="{ISSUES}">Report a problem</a> · <a href="/privacy/">Privacy</a> · <a href="/eula/">Licence (EULA)</a></div></footer>
{script}</body>
</html>
"""
    doc = prefix_links(doc)
    target = os.path.join(OUT, path.strip("/"), "index.html")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        f.write(doc)
    return path


def prefix_links(doc):
    """Root-relative href/src ("/formats/") get BASE_PATH in front; full URLs and "//" are left alone."""
    return re.sub(r'(href|src)="/(?!/)', lambda m: f'{m.group(1)}="{BASE_PATH}/', doc)


def md_to_html(md):
    """Tiny Markdown subset for EULA.md: # / ## headings, paragraphs, **bold**, *italic*, `code`, [text](url)."""
    import re
    def inline(t):
        t = e(t, quote=False)
        t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
        t = re.sub(r"\*(.+?)\*", r"<i>\1</i>", t)
        t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
        return re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', t)
    out = []
    for block in re.split(r"\n\s*\n", md.strip()):
        text = " ".join(line.strip() for line in block.splitlines())
        m = re.match(r"(#{1,3}) (.*)", text)
        out.append(f"<h{len(m.group(1))}>{inline(m.group(2))}</h{len(m.group(1))}>" if m else f"<p>{inline(text)}</p>")
    return "\n".join(out)


DEMO_VIDEO = "https://youtu.be/ARADPmUerok"

# The six Marketplace screenshots (site/img/<name>.webp, 1600x920, caption bar built in).
SHOTS = [
    ("text-view", "A Spring Boot log in Loglight: coloured levels, folded stack trace, error and warning counts"),
    ("table-big-file", "A 286 MB log with 1.8 million entries open in the Loglight table"),
    ("filter", "The Loglight Filter panel with level checkboxes and text, logger and thread filters"),
    ("patterns", "The Patterns tab grouping repeating errors with counts"),
    ("copy-for-ai", "Copy Error for AI: the copied prompt with secrets masked"),
    ("custom-format", "An unrecognised log: levels still highlighted, with Add a format in the bar"),
]
SHOT_ALT = dict(SHOTS)


def shot(name, lazy=True):
    return (f'<figure class="shot"><img src="/img/{name}.webp" width="1600" height="920" alt="{e(SHOT_ALT[name])}"'
            + (' loading="lazy"' if lazy else '') + '></figure>')


def slideshow(light=False):
    figs = "".join(
        f'<figure><img src="/img/{n}.webp" width="1600" height="920" alt="{e(a)}"'
        + ('' if i == 0 else ' loading="lazy"') + '></figure>' for i, (n, a) in enumerate(SHOTS))
    dots = "".join(f'<button type="button" aria-label="Screenshot {i + 1}"></button>' for i in range(len(SHOTS)))
    return (f'<div class="slides{" light" if light else ""}" data-slides aria-roledescription="carousel" aria-label="Screenshots">'
            f'<div class="track" tabindex="0">{figs}</div>'
            '<button type="button" class="nav prev" aria-label="Previous screenshot">&#8249;</button>'
            '<button type="button" class="nav next" aria-label="Next screenshot">&#8250;</button>'
            f'<div class="dots">{dots}</div></div>')


# Slideshow behaviour: arrows, dots, keyboard, autoplay every 5 s that stops once the visitor
# interacts (and never runs with reduced motion). Without JavaScript the strip still scrolls.
SLIDES_JS = """
document.querySelectorAll('[data-slides]').forEach(function(root){
  var track=root.querySelector('.track'),slides=track.children,dots=root.querySelectorAll('.dots button'),i=0,timer=null;
  function go(n){i=(n+slides.length)%slides.length;track.scrollTo({left:slides[i].offsetLeft-track.offsetLeft,behavior:'smooth'});mark();}
  function mark(){dots.forEach(function(d,k){d.setAttribute('aria-current',k===i?'true':'false');});}
  function stop(){if(timer){clearInterval(timer);timer=null;}}
  root.querySelector('.prev').onclick=function(){stop();go(i-1);};
  root.querySelector('.next').onclick=function(){stop();go(i+1);};
  dots.forEach(function(d,k){d.onclick=function(){stop();go(k);};});
  track.addEventListener('keydown',function(ev){if(ev.key==='ArrowRight'){stop();go(i+1);ev.preventDefault();}if(ev.key==='ArrowLeft'){stop();go(i-1);ev.preventDefault();}});
  var t;track.addEventListener('scroll',function(){clearTimeout(t);t=setTimeout(function(){var n=Math.round(track.scrollLeft/track.clientWidth);if(n!==i){i=n;mark();}},80);});
  ['pointerdown','wheel','touchstart'].forEach(function(ev){track.addEventListener(ev,stop,{passive:true});});
  root.addEventListener('mouseenter',function(){root.dataset.hover=1;});root.addEventListener('mouseleave',function(){delete root.dataset.hover;});
  mark();
  if(!matchMedia('(prefers-reduced-motion: reduce)').matches){timer=setInterval(function(){if(!root.dataset.hover&&!document.hidden)go(i+1);},5000);}
});
"""


def video_link():
    # A plain link with a poster, not an embed: nothing from YouTube loads on this site.
    return (f'<a class="video" href="{DEMO_VIDEO}" aria-label="Play the Loglight demo video on YouTube">'
            '<img src="/img/demo-video.webp" width="1600" height="900" alt="Loglight demo video" loading="lazy"></a>')


def icon(kind):
    paths = {
        "detect": '<path d="M4 6h16M4 12h10M4 18h13"/>',
        "jump": '<path d="M12 5v14M5 12l7 7 7-7"/>',
        "trace": '<path d="M7 4v16M7 8h6M7 14h9M7 20h4"/>',
        "filter": '<path d="M4 5h16l-6 8v5l-4 2v-7z"/>',
        "big": '<path d="M4 4h16v16H4zM4 10h16M10 10v10"/>',
        "ai": '<path d="M12 3l2 5 5 2-5 2-2 5-2-5-5-2 5-2z"/>',
    }
    return ('<span class="ico"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{paths[kind]}</svg></span>')


LEVELS = [("l-err", r"ERROR|FATAL|SEVERE|CRITICAL|error|fatal|crit|emerg|alert"),
          ("l-warn", r"WARN|WARNING|warn|warning"), ("l-info", r"INFO|info|notice"), ("l-dim", r"DEBUG|TRACE|debug|trace")]


def colour_log(text):
    """Escapes a sample log and colours it roughly the way Loglight does: levels, exceptions, stack frames."""
    out = []
    for line in text.split("\n"):
        t = e(line, quote=False)
        if re.match(r"\s+(at |File |\.\.\. \d+ more)|#\d+ |\s+\^", line) or line.startswith("Traceback"):
            out.append(f'<span class="l-dim">{t}</span>'); continue
        if re.match(r"(Caused by: |[\w.$]+(Exception|Error)\b)", line):
            out.append(f'<span class="l-err">{t}</span>'); continue
        for cls, words in LEVELS:
            m = re.search(rf"(?<![\w-])({words})(?![\w-])", t)
            if m:
                t = t[:m.start()] + f'<span class="{cls}">{m.group(1)}</span>' + t[m.end():]
                break
        out.append(t)
    return "\n".join(out)


def install_block():
    return (f'<p><a class="btn" href="{MARKETPLACE}">Get Loglight from JetBrains Marketplace</a></p>'
            '<p>Or in your IDE: <b>Settings → Plugins → Marketplace</b>, search for <b>Loglight</b>, click <b>Install</b>.'
            '</p>')


def build():
    os.makedirs(OUT, exist_ok=True)
    pages = []
    with open(os.path.join(OUT, "style.css"), "w") as f:
        f.write(CSS.strip() + "\n")
    with open(os.path.join(OUT, "favicon.svg"), "w") as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="6" fill="#c2410c"/>'
                '<rect x="7" y="8" width="18" height="3" rx="1.5" fill="#fff"/><rect x="7" y="14.5" width="12" height="3" rx="1.5" fill="#fff"/>'
                '<rect x="7" y="21" width="15" height="3" rx="1.5" fill="#fff"/></svg>\n')

    format_list = "".join(
        f'<li><a href="/formats/{fm["slug"]}/">{e(fm["name"])}</a></li>' for fm in FORMATS)

    # ---- home
    pages.append(page("/", "Loglight: log file viewer for IntelliJ IDEA, PyCharm and other JetBrains IDEs",
        "Loglight makes .log files readable in JetBrains IDEs: automatic format detection, coloured levels, folded and clickable stack traces, filters, a table view and large-file mode. Runs offline.",
        f"""<section class="band hero"><div class="in">
<p class="eyebrow">Free plugin for JetBrains IDEs</p>
<h1>Readable log files in your JetBrains IDE</h1>
<p class="lead">Open a <code>.log</code> file and it's readable straight away: levels in colour, stack traces folded and clickable, errors counted and one click away. No regex setup, no restart, and nothing leaves your machine.</p>
<p class="cta"><a class="btn" href="{MARKETPLACE}">Install from JetBrains Marketplace</a><a class="btn ghost" href="#demo">Watch the 1-minute demo</a></p>
<p class="small">Works in <b>IntelliJ IDEA, PyCharm, WebStorm, PhpStorm, GoLand, Rider, RubyMine</b> and <b>Android Studio</b>, 2025.2 and newer.</p>
{slideshow()}
</div></section>

<section class="band"><div class="in">
<h2 class="center" style="margin-top:0">What you get</h2>
<p class="section-lead center">Everything is free. Formats are detected for you, and your own format takes a minute to add.</p>
<div class="tiles">
<div class="tile">{icon("detect")}<h3>Automatic format detection</h3><p>13 common formats, from Spring Boot and Logback to Python, Rails, nginx and JSON lines. Rotated logs and <code>catalina.out</code> too.</p></div>
<div class="tile">{icon("jump")}<h3>Jump straight to errors</h3><p>Error and warning counts in a bar above the log. Click a count to jump; marks on the scrollbar show where they are.</p></div>
<div class="tile">{icon("trace")}<h3>Stack traces you can use</h3><p>Long traces fold. Ctrl+click (Cmd+click) a frame to open the source line, in Java, Kotlin, Python, JS/TS, PHP, C# and Go.</p></div>
<div class="tile">{icon("filter")}<h3>Filters and patterns</h3><p>Filter by level, text, logger or thread. See which errors repeat, and how often, on the Patterns tab.</p></div>
<div class="tile">{icon("big")}<h3>Hundreds of MB? No problem</h3><p>Logs too large for the editor open in a sortable table that reads only what's on screen, with JSON fields as columns.</p></div>
<div class="tile">{icon("ai")}<h3>Copy an error for AI</h3><p>The error, its stack trace and the lines before it, ready for any AI chat, with emails, IPs, tokens and keys masked.</p></div>
</div>
<p class="center" style="margin-top:22px"><a href="/features/">All features</a> · <a href="/privacy/">No network connections, no telemetry, no account</a></p>
</div></section>

<section class="band soft" id="demo"><div class="in">
<h2 class="center" style="margin-top:0">See it in under a minute</h2>
<p class="section-lead center">Open a log, jump to the error, copy it for AI, open a 286 MB file and filter it. The video opens on YouTube.</p>
{video_link()}
</div></section>

<h2>Supported log formats</h2>
<ul class="grid">{format_list}<li><a href="/formats/custom/">Your own format<small>pattern + live tester</small></a></li><li><a href="/formats/log-exports/">Kibana, Datadog, Splunk exports<small>from 0.3.2</small></a></li></ul>
<p>Not on the list? Lines that match no format still get timestamps and level words highlighted, and you can <a href="/formats/custom/">add your own format</a> in a minute.</p>

<h2>Install in three steps</h2>
<ol class="steps">
<li>In your IDE, open <b>Settings → Plugins → Marketplace</b>.</li>
<li>Search for <b>Loglight</b> and click <b>Install</b>.</li>
<li>Open any <code>.log</code> file. That's it. <a href="/getting-started/">Getting started</a></li>
</ol>
<p class="center" style="margin-top:26px"><a class="btn" href="{MARKETPLACE}">Get Loglight from JetBrains Marketplace</a></p>
""", script=SLIDES_JS))


    # ---- getting started
    pages.append(page("/getting-started/", "Getting started with Loglight",
        "Install Loglight, open a log, jump between errors, filter, and use the table view. Four steps.",
        f"""<h1>Getting started</h1>
{install_block()}
<h2>1. Open a log file</h2>
<p>Open any <code>.log</code> file in the editor. Loglight detects the format from the first lines and shows it in the bar above the file, with the number of errors and warnings. If the guess is wrong, click <b>Re-detect</b>, or add your own format under <b>Settings</b> (link in the same bar).</p>
{shot("text-view")}
<h2>2. Jump to the problems</h2>
<p>Click the error or warning count in the bar to go to the next one. From the keyboard:</p>
<table><tr><th>Action</th><th>Windows / Linux</th></tr>
<tr><td>Next / Previous Problem (warning or error)</td><td><code>Alt+PageDown</code> / <code>Alt+PageUp</code></td></tr>
<tr><td>Next / Previous Error</td><td><code>Ctrl+Alt+PageDown</code> / <code>Ctrl+Alt+PageUp</code></td></tr></table>
<p>All of these are in the editor's right-click menu and can be changed under <b>Settings → Keymap</b>. Ctrl+click (Cmd+click on macOS) a stack frame to open the source line.</p>
<h2>3. Filter, group and switch to the table</h2>
<p>Open <b>View → Tool Windows → Loglight</b>. The <b>Filter</b> tab hides levels, text, loggers or threads (hidden lines fold into "⋯ N lines hidden by filter"). The <b>Patterns</b> tab groups repeating messages so you can see what's noisy. Switch the editor from <b>Text</b> to <b>Table</b> at the bottom of the editor for one row per entry, with JSON fields as columns.</p>
{shot("filter")}
<h2>4. Ask an AI about an error</h2>
<p>Right-click an error line and choose <b>Copy Error for AI</b>. Loglight copies the entry, its stack trace and the lines before it as a prompt, with emails, IP addresses, tokens and keys masked. Paste it into any AI chat.</p>
{shot("copy-for-ai")}
<h2 id="ideolog">Using Ideolog or another log plugin too?</h2>
<p>Only one plugin can own <code>*.log</code>. Under <b>Settings → Editor → File Types</b>, select <b>Loglight Log</b> and make sure <code>*.log</code> is listed there.</p>
<h2 id="other-files">Opening files that don't end in .log</h2>
<p>From Loglight 0.3.2, rotated logs such as <code>app.log.1</code> or <code>app.log.2026-12-10</code>, and <code>.out</code> files such as Tomcat's <code>catalina.out</code> or <code>nohup.out</code>, open in Loglight directly. For any other text file, such as <code>server.txt</code>, right-click it and choose <b>Open as Loglight</b>; it stays that way after a restart.</p>
<p>On 0.3.1 and earlier, add the pattern (for example <code>*.log.*</code>) to <b>Loglight Log</b> under <b>Settings → Editor → File Types</b>.</p>
<h2>Settings</h2>
<p><b>Settings → Tools → Loglight</b>: stack-trace folding, the bar on top of logs, custom formats with a live tester, and the Copy Error for AI prompt. Colours: <b>Settings → Editor → Color Scheme → Loglight</b>.</p>
"""))

    # ---- formats index
    rows = "".join(f'<li><a href="/formats/{fm["slug"]}/">{e(fm["name"])}<small>{fm["fields"].split(",")[0]} …</small></a></li>' for fm in FORMATS)
    pages.append(page("/formats/", "Log formats Loglight detects",
        "Spring Boot, Logback, Log4j, java.util.logging, Python, Laravel, Rails, Android logcat, nginx, access logs, syslog, logfmt and JSON lines, detected automatically.",
        f"""<h1>Supported log formats</h1>
<p class="lead">Loglight reads the first 64 KB of a log and picks the format that fits most lines. Banners, blank lines and stack traces at the top are skipped, so they don't break detection.</p>
<ul class="grid">{format_list}</ul>
<h2>Something else</h2>
<ul class="grid"><li><a href="/formats/custom/">Your own format<small>pattern + live tester</small></a></li><li><a href="/formats/log-exports/">Kibana, Datadog, Splunk and CloudWatch exports<small>from 0.3.2</small></a></li></ul>
<p>Lines that match no format still get timestamps and level words (ERROR, WARN, <code>[error]</code>, <code>level=warn</code>…) highlighted and counted.</p>
<p>A common format is missing? <a href="{ISSUES}/new">Open an issue</a> with 5 to 10 sample lines, with anything sensitive removed.</p>
"""))

    # ---- one page per format
    for fm in FORMATS:
        notes = "".join(f"<li>{n}</li>" for n in fm["notes"])
        pages.append(page(f"/formats/{fm['slug']}/", fm["title"],
            f"Open {fm['name']} logs in a JetBrains IDE with automatic detection, coloured levels, folded stack traces and error navigation. No setup.",
            f"""<p><a href="/formats/">← All formats</a></p>
<h1>{e(fm['name'])} logs</h1>
<p class="lead">{fm['intro']}</p>
<h2>Example</h2>
<pre><code>{colour_log(fm['sample'])}</code></pre>
<h2>What Loglight reads</h2>
<p>{fm['fields']}.</p>
<h2>Notes</h2>
<ul>{notes}</ul>
<h2>Try it</h2>
<p>Install Loglight, then open your log. The bar above the file should say <b>{e(fm['shown'])}</b>. If it doesn't, click <b>Re-detect</b>, or <a href="{ISSUES}/new">send us a few sample lines</a>.</p>
{install_block()}
"""))

    # ---- custom format
    pages.append(page("/formats/custom/", "Add your own log format to Loglight",
        "Teach Loglight a new log format with one Java regular expression and named groups, tested live as you type.",
        f"""<p><a href="/formats/">← All formats</a></p>
<h1>Your own log format</h1>
<p class="lead">If your log uses a layout Loglight doesn't know, describe one line with a regular expression. The live tester shows what matched as you type.</p>
<h2>Steps</h2>
<ol>
<li>Open <b>Settings → Tools → Loglight</b>.</li>
<li>Under custom formats, click <b>+</b>. A starter pattern is filled in.</li>
<li>Paste a few lines from your log into the test box.</li>
<li>Edit the pattern until the tester shows each part in the right place. Click <b>OK</b>. Open logs update at once, with no restart.</li>
</ol>
{shot("custom-format")}
<h2>Named groups</h2>
<p>Patterns are Java regular expressions matched against a whole line. Name the parts you want highlighted:</p>
<table><tr><th>Group</th><th>Used for</th></tr>
<tr><td><code>(?&lt;time&gt;…)</code></td><td>timestamp (muted)</td></tr>
<tr><td><code>(?&lt;level&gt;…)</code></td><td>level: colours, counts, Next/Previous Problem</td></tr>
<tr><td><code>(?&lt;thread&gt;…)</code></td><td>thread (muted, filterable)</td></tr>
<tr><td><code>(?&lt;logger&gt;…)</code></td><td>logger or class (filterable)</td></tr>
<tr><td><code>(?&lt;msg&gt;…)</code></td><td>the message</td></tr></table>
<h2>Example</h2>
<p>For lines like these:</p>
<pre><code>[28/11/2026 10:15:30.123] &lt;INFO&gt; (worker-1) billing.Invoice | Invoice 1001 created
[28/11/2026 10:15:32.450] &lt;ERROR&gt; (worker-1) billing.Payment | Payment 1001 failed</code></pre>
<p>use:</p>
<pre><code>^\\[(?&lt;time&gt;[^\\]]+)\\] &lt;(?&lt;level&gt;\\w+)&gt; \\((?&lt;thread&gt;[^)]+)\\) (?&lt;logger&gt;\\S+) \\| (?&lt;msg&gt;.*)$</code></pre>
<p>Custom formats are tried before the built-in ones. Stack traces under a matching line are still recognised and folded.</p>
"""))

    # ---- log exports (0.3.2)
    pages.append(page("/formats/log-exports/", "Open Kibana, Datadog, Splunk and CloudWatch log exports in your IDE",
        "Open CSV, NDJSON and JSON log exports from Kibana/Elasticsearch, Datadog, Splunk, CloudWatch Logs Insights and Grafana Loki as a readable log in a JetBrains IDE.",
        f"""<p><a href="/formats/">← All formats</a></p>
<h1>Log exports from Kibana and other log tools</h1>
<p class="note">Available from Loglight 0.3.2.</p>
<p class="lead">Exported search results from your log platform open as a normal Loglight log: levels coloured, stack traces kept together, errors counted, and the export file left unchanged.</p>
<h2>Supported exports</h2>
<ul>
<li>Kibana / Elastic: Discover CSV (picked columns or <code>_source</code>), NDJSON, Elasticsearch search responses and ES|QL responses</li>
<li>Datadog Log Explorer CSV and JSON</li>
<li>Splunk CSV and JSON</li>
<li>CloudWatch Logs Insights CSV and JSON</li>
<li>Grafana Loki JSON</li>
</ul>
<h2>How</h2>
<ol>
<li>Save the export into your project (or open it from disk).</li>
<li>Right-click the file in the Project view or its editor tab and choose <b>Open in Loglight</b>, or click the link in the bar above the export.</li>
</ol>
<p>Columns such as <code>@timestamp</code>, <code>log.level</code>, <code>message</code> and <code>error.stack_trace</code> are mapped automatically. Multi-line stack traces are kept, and newest-first exports are put back in time order. The IDE's own CSV and JSON editors still open these files as before.</p>
"""))

    # ---- features
    pages.append(page("/features/", "Loglight features",
        "Everything Loglight does: detection, highlighting, stack traces, navigation, filters, pattern grouping, table view, large-file mode and Copy Error for AI.",
        f"""<h1>Features</h1>
<p class="lead">Everything below is free. Click through the screenshots, or watch the <a href="{DEMO_VIDEO}">1-minute demo</a>.</p>
<div class="wide" style="margin-top:28px;margin-bottom:8px">{slideshow(light=True)}</div>

<div class="wide">
<div class="frow"><div class="txt"><h2>Readable the moment you open it</h2>
<p>The format is detected and shown in a bar above the log, with the number of errors and warnings.</p>
<ul><li>ERROR and WARN stand out, DEBUG and TRACE step back</li><li>Long stack traces fold; Ctrl/Cmd+click a frame opens the source</li><li>Click a count to jump to the next error or warning</li></ul></div>
{shot("text-view", lazy=False)}</div>

<div class="frow flip"><div class="txt"><h2>Filter by level, text, logger or thread</h2>
<p>Hide what you don't need. Stack traces stay with their entry, and new lines are filtered as they arrive.</p>
<ul><li>Plain text or <code>/regex/</code>, and text to exclude</li><li>Works in the text view and the table</li></ul></div>
{shot("filter")}</div>

<div class="frow"><div class="txt"><h2>See which errors repeat</h2>
<p>The Patterns tab groups repeating messages, such as "Order &lt;*&gt; not found" ×1,204, most frequent first.</p>
<ul><li>Step through each occurrence</li><li>Hide a noisy pattern, or show only the one you care about</li></ul></div>
{shot("patterns")}</div>

<div class="frow flip"><div class="txt"><h2>Hundreds of MB? It opens in a table</h2>
<p>Logs too large for the editor open in a sortable table that reads only what's on screen.</p>
<ul><li>One row per entry: time, level, thread, logger, message</li><li>JSON fields become columns</li><li>Follows the file as it grows</li></ul></div>
{shot("table-big-file")}</div>

<div class="frow"><div class="txt"><h2>Copy an error for any AI chat</h2>
<p>Right-click an error and choose Copy Error for AI. You get the error, its stack trace and the lines before it, as a ready prompt.</p>
<ul><li>Emails, IPs, tokens, keys and card numbers masked</li><li>The prompt template is yours to edit</li></ul></div>
{shot("copy-for-ai")}</div>

<div class="frow flip"><div class="txt"><h2>Any other format still works</h2>
<p>Lines that match no format still get levels and timestamps highlighted. <a href="/formats/custom/">Add your own format</a> with one pattern and a live tester.</p></div>
{shot("custom-format")}</div>
</div>

<h2>All the details</h2>
<h3 style="margin-top:20px">Reading logs</h3>
<table>
<tr><td>Format detection</td><td>13 built-in formats, generic highlighting for the rest, custom formats with a live tester</td></tr>
<tr><td>Other file names</td><td>rotated logs (<code>app.log.1</code>, <code>app.log.2026-12-10</code>) and <code>.out</code> files open in Loglight; <i>Open as Loglight</i> for any other text file, <i>Open as Plain Text</i> to undo</td></tr>
<tr><td>Log exports</td><td>Kibana/Elastic CSV and NDJSON, Elasticsearch responses, Datadog, Splunk, CloudWatch Logs Insights and Grafana Loki exports open as logs</td></tr>
<tr><td>Highlighting</td><td>levels, exceptions, timestamps, threads and loggers; works in light and dark themes; every colour customisable</td></tr>
<tr><td>Stack traces</td><td>folded after the first frames (number configurable); Ctrl/Cmd+click a frame opens the source line (Java/Kotlin, Python, JS/TS, PHP, C#, Go)</td></tr>
<tr><td>Navigation</td><td>error/warning counts in the bar (click to jump), scrollbar marks, Next/Previous Problem, Next/Previous Error</td></tr>
<tr><td>Console output</td><td>ANSI colour codes hidden and their colours applied</td></tr>
<tr><td>Growing logs</td><td>heavy work runs in the background, so big and growing logs don't freeze the IDE; files stay editable</td></tr>
</table>
<h3 style="margin-top:28px">Understanding errors</h3>
<table>
<tr><td>Filters</td><td>levels, text or <code>/regex/</code>, exclude text, logger, thread; stack traces stay with their entry; new lines are filtered as they arrive</td></tr>
<tr><td>Pattern grouping</td><td>repeating messages grouped ("Order &lt;*&gt; not found" ×1,204), most frequent first; step through or hide them</td></tr>
<tr><td>Table view</td><td>one row per entry with time, level, thread, logger, message and JSON fields as columns; sortable; follows the file as it grows</td></tr>
<tr><td>Large-file mode</td><td>logs too large for the editor (hundreds of MB or more) open in the table, which reads only what's on screen</td></tr>
<tr><td>Copy Error for AI</td><td>the error, its stack trace and the lines before it, as a prompt for any AI chat, with emails, IPs, tokens, keys and card numbers masked; prompt template editable</td></tr>
</table>
{install_block()}
""", script=SLIDES_JS))


    # ---- EULA, generated from EULA.md so the two never differ
    pages.append(page("/eula/", "Loglight End User License Agreement",
        "The licence terms for Loglight - Log File Viewer.", md_to_html(open(os.path.join(OUT, "..", "EULA.md"), encoding="utf-8").read())))

    # ---- privacy
    pages.append(page("/privacy/", "Loglight privacy policy",
        "Loglight runs entirely on your machine: no network connections, no telemetry, no account.",
        """<h1>Privacy policy</h1>
<p><i>Effective 1 December 2026</i></p>
<p><b>Loglight - Log File Viewer</b> is a plugin for JetBrains IDEs by Shaik Khaja Hussain (javageeks).</p>
<h2>What Loglight does with your data</h2>
<ul>
<li><b>Everything stays on your computer.</b> Loglight reads log files you open in the IDE and analyses them locally.</li>
<li><b>No network connections.</b> The plugin does not connect to any server, ours or anyone else's.</li>
<li><b>No telemetry or analytics.</b> We do not collect usage statistics, crash reports, or any identifiers.</li>
<li><b>No account.</b> You do not sign in to anything to use Loglight.</li>
<li><b>Settings</b> (custom formats, colours, the AI prompt template) are stored by the IDE in its normal configuration folder on your computer.</li>
</ul>
<h2>Copy Error for AI</h2>
<p>"Copy Error for AI" puts a prompt containing log text on your <b>clipboard</b> only. Before copying, Loglight masks common secrets and personal data (for example emails, IP addresses, passwords in <code>key=value</code> form, tokens, API keys and card numbers). Masking is best-effort. Check the text before pasting it into any other tool, since what happens after you paste is governed by that tool's own terms.</p>
<h2>JetBrains</h2>
<p>Installing and updating plugins through JetBrains Marketplace is handled by JetBrains under JetBrains' own privacy policy. If Loglight becomes a paid plugin, licences will be handled by JetBrains, and we may receive the order details JetBrains shares with plugin vendors (such as name, country and licence type), used only to provide the licence and support.</p>
<h2>This website</h2>
<p>This site uses no cookies, analytics or trackers, and embeds nothing from other sites. The demo video is a plain link to YouTube; YouTube's own privacy policy applies once you open it. It is hosted on GitHub Pages, which processes standard request data (such as IP addresses) to serve and protect the site.</p>
<h2>Contact</h2>
<p>Questions: <a href="mailto:hello.meensat@gmail.com">hello.meensat@gmail.com</a></p>
"""))

    # ---- 404, robots, sitemap, headers
    with open(os.path.join(OUT, "404.html"), "w") as f:
        f.write(prefix_links(f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Not found | Loglight</title>'
                f'<link rel="stylesheet" href="/style.css"></head><body><main><h1>Page not found</h1>'
                f'<p><a href="/">Loglight docs home</a></p></main></body></html>\n'))
    with open(os.path.join(OUT, "robots.txt"), "w") as f:
        f.write(f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n")
    urls = "".join(f"<url><loc>{BASE_URL}{p}</loc><lastmod>{TODAY}</lastmod></url>" for p in pages)
    with open(os.path.join(OUT, "sitemap.xml"), "w") as f:
        f.write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    print(f"{len(pages)} pages written to {os.path.normpath(OUT)}")


if __name__ == "__main__":
    build()
