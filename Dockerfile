# Starboard: Python's standard library, plus cryptography (open source, see THIRD-PARTY.md) to encrypt full backups
# (DASH-260); it is loaded only while one is made. Pillow left with Live TV's white logos (20 November 2026).
# Nothing is compiled, so every build stays small and quick.
FROM python:3.12-alpine AS system

# tzdata: download hours follow the server's local time (TZ). apk upgrade: every package of the base image takes
# Alpine's fixed version at build (zlib's CVE-2026-4738 on 8 November 2026; krb5-libs, 16 high CVEs fixed in
# 1.22.3, on 11 November 2026), so a fix in Alpine reaches the next build with no change here.
# pip is not needed to run Starboard, and is one less thing to keep patched; nor are these parts of Python's standard
# library: pip's own copy in ensurepip, the IDLE editor, 2to3, help() texts, Tk windows, the turtle demos and the
# files for building C extensions. Nothing in Starboard imports them.
# The standard library is compiled once here with -OO (no docstrings or assert checks), the form Starboard runs with
# (PYTHONOPTIMIZE=2 below): without it, every start compiled each module again in memory. About 1.5 MB less memory at
# idle and 3 MB less at the start-up peak (DASH-748). The plain compiled files are removed, as nothing reads them.
RUN apk upgrade --no-cache && apk add --no-cache tzdata \
 && (pip install --no-cache-dir --only-binary=:all: "cryptography==50.0.2" \
     || echo "No ready-made cryptography for this processor: full backups cannot be made here") \
 && pip uninstall -y -q pip \
 && L=/usr/local/lib/python3.12 \
 && rm -rf "$L/ensurepip" "$L/idlelib" "$L/lib2to3" "$L/pydoc_data" "$L/tkinter" "$L/turtledemo" "$L/turtle.py" \
           "$L"/__pycache__/turtle.* "$L"/config-3.12-* "$L"/lib-dynload/_tkinter.* /usr/local/bin/idle3* \
           /usr/local/bin/pydoc3* /usr/local/bin/2to3* \
 && find "$L" -name '*.pyc' -delete && python -OO -m compileall -q -j 0 "$L" \
 && addgroup -S -g 10001 starboard && adduser -S -u 10001 -G starboard -H -h /app starboard \
 && mkdir -p /data && chown starboard:starboard /data && chmod 700 /data

# The page scripts and style sheets without their comments and indentation (DASH-573): about 35 KB less on a page's first
# visit and about 0.4 MB less in the image. Done in its own stage so the image holds only the result, not both.
FROM system AS web
COPY tools/minify.py /minify.py
COPY web /web
RUN python /minify.py /web

# The system above as one layer. Removing files in a later layer only hides them (the base image's layers still
# hold them), and apk upgrade kept a second copy of every package it replaced: one layer keeps neither.
FROM scratch
COPY --from=system / /
ENV PATH=/usr/local/bin:/usr/local/sbin:/usr/sbin:/usr/bin:/sbin:/bin \
    LANG=C.UTF-8
LABEL org.opencontainers.image.source="https://github.com/TheMightyTRex/starboard"

WORKDIR /app
COPY --chown=root:root VERSION ./
COPY --chown=root:root starboard ./starboard
COPY --from=web --chown=root:root /web ./web
# Plug-ins that ship inside Starboard, such as Live TV (DASH-285).
COPY --chown=root:root plugins ./plugins
# Compiled once here with -OO, so Python does not compile Starboard again at every start (start-up 430 ms to 204 ms), then
# readable by the app's user whatever permissions the files had on the host. Only files whose permissions are wrong
# are changed: a chmod of every file copied all of them into this layer a second time (about 10 MB). (COPY --chmod
# would do it with no layer but needs a newer Docker than some servers that build this image have.)
RUN python -OO -m compileall -q -j 0 /app/starboard \
 && find /app -type d \( ! -perm -555 -o -perm /022 \) -exec chmod a+rx,go-w {} + \
 && find /app -type f \( ! -perm -444 -o -perm /022 \) -exec chmod a+r,go-w {} +

ENV STARBOARD_PORT=8095 \
    STARBOARD_DATA=/data \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONOPTIMIZE=2 \
    PYTHONUNBUFFERED=1

USER starboard
EXPOSE 8095
HEALTHCHECK --interval=60s --timeout=5s --start-period=10s \
  CMD wget -q -O /dev/null http://127.0.0.1:${STARBOARD_PORT}/healthz || exit 1
CMD ["python", "-m", "starboard"]
