FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive \
    DISPLAY=:1 \
    SCREEN_WIDTH=1920 \
    SCREEN_HEIGHT=1080 \
    SCREEN_DEPTH=24 \
    VNC_PASSWORD=""

# Один шар: системні пакети + Chrome deps + сам Chrome
# (раніше було два окремих apt-get — зайвий час на update та завантаження індексів)
RUN apt-get update && apt-get install -y --no-install-recommends \
    wget curl python3 python3-pip \
    xvfb x11vnc novnc websockify socat \
    fonts-liberation libasound2 libatk-bridge2.0-0 libatk1.0-0 \
    libcairo2 libcups2 libdbus-1-3 libdrm2 libgbm1 libgcc-s1 \
    libglib2.0-0 libgtk-3-0 libnspr4 libnss3 libpango-1.0-0 \
    libx11-6 libxcb1 libxcomposite1 libxcursor1 libxdamage1 \
    libxext6 libxfixes3 libxi6 libxrandr2 libxrender1 libxss1 libxtst6 \
    xdg-utils \
    && wget -q -O /tmp/chrome.deb \
        https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb \
    && apt-get install -y --no-install-recommends /tmp/chrome.deb \
    && rm /tmp/chrome.deb \
    && rm -rf /var/lib/apt/lists/*

# Python пакети (без playwright — він не потрібен і тягне ~500MB браузерів)
RUN pip3 install --no-cache-dir \
    selenium \
    requests \
    undetected-chromedriver \
    websocket-client

WORKDIR /app
COPY start.sh /start.sh
COPY example.py /app/example.py
COPY cdp_proxy.py /app/cdp_proxy.py
RUN chmod +x /start.sh

EXPOSE 5900 6080 9222
CMD ["/start.sh"]
