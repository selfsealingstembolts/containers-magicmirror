# build container
FROM quay.io/fedora/nodejs-24:latest@sha256:bf14eea0706a523eee141bfd520a4721fe4bfa2cec5c7b731ec5000634a5b348 as builder

USER 0

RUN dnf update -y && \
    dnf install -y python3 python3-GitPython git && \
    dnf clean -y all
USER 1001


# clone source
# renovate: datasource=github-releases depName=MagicMirrorOrg/MagicMirror
ENV MAGICMIRROR_VERSION=v2.33.0
RUN git clone --branch "$MAGICMIRROR_VERSION" --depth 1 https://github.com/MagicMirrorOrg/MagicMirror

# build
WORKDIR /opt/app-root/src/MagicMirror
RUN npm run install-mm && \
    cp config/config.js.sample config/config.js

# clone modules
COPY clone.py modules-list.json .
RUN python3 clone.py "modules-list.json" "modules/custom"
RUN for d in modules/custom/*; do \
        cd "$d" && echo "Installing module $(pwd)" && npm install && cd /opt/app-root/src/MagicMirror; \
    done
RUN mv modules/custom/* modules/

# copy css assets
COPY css/ css/

# runner container
FROM quay.io/fedora/nodejs-24-minimal:latest@sha256:42ccce097639709f4d2b90c8aae131360f8a764bd32e0606aad9d77d464a56fe as runner

# copy from build
COPY --from=builder /opt/app-root/src/MagicMirror /opt/app-root/src

# healthcheck
COPY --chmod=755 healthcheck.sh /opt/app-root/healthcheck.sh

# set http port used for healthcheck
ENV HTTP_PORT=8080

# use init wrapper
COPY --chmod=755 run.sh /opt/app-root/run.sh
ENV INIT_WRAPPER=true
ENV NODE_CMD="/opt/app-root/run.sh"

# fedora-minimal image does not set this env var, so do it ourselves
ENV STI_SCRIPTS_PATH="/usr/libexec/s2i"
CMD /usr/libexec/s2i/run
