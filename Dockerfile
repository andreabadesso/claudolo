FROM nixos/nix:latest

# Enable flakes
RUN mkdir -p /etc/nix && \
    echo "experimental-features = nix-command flakes" >> /etc/nix/nix.conf

# Install packages (ncurses for terminal, glibcLocales for unicode, chromium for browser)
RUN nix profile install nixpkgs#nodejs nixpkgs#tmux nixpkgs#shadow nixpkgs#ncurses nixpkgs#glibcLocales nixpkgs#chromium

# Terminal and locale settings
ENV TERM=xterm-256color
ENV LANG=en_US.UTF-8
ENV LC_ALL=en_US.UTF-8
ENV LOCALE_ARCHIVE=/root/.nix-profile/lib/locale/locale-archive

# Setup npm global directory and install claude-code
ENV NPM_CONFIG_PREFIX=/opt/npm-global
ENV PATH=/opt/npm-global/bin:$PATH
RUN mkdir -p /opt/npm-global && \
    npm install -g @anthropic-ai/claude-code @playwright/mcp

# Tell Playwright to use system Chromium
ENV PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1
ENV PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH=/root/.nix-profile/bin/chromium

# Create claude user (shadow provides useradd)
RUN echo "root:x:0:" > /etc/group && \
    echo "claude:x:1000:" >> /etc/group && \
    echo "root:x:0:0:root:/root:/bin/bash" > /etc/passwd && \
    echo "claude:x:1000:1000:claude:/home/claude:/bin/bash" >> /etc/passwd && \
    mkdir -p /home/claude && \
    chown -R 1000:1000 /home/claude

# Setup directories
RUN mkdir -p /shared && chown 1000:1000 /shared

# Tmux config
RUN echo -e 'set -g mouse on\nset -g history-limit 50000' > /home/claude/.tmux.conf && \
    chown 1000:1000 /home/claude/.tmux.conf

# Configure Playwright MCP for Claude (headless mode for container)
RUN echo '{"mcpServers":{"playwright":{"command":"npx","args":["@playwright/mcp@latest","--headless"]}}}' > /home/claude/.claude.json && \
    chown 1000:1000 /home/claude/.claude.json

WORKDIR /shared
USER claude

# Keep container alive - user will exec into it
CMD ["sleep", "infinity"]
