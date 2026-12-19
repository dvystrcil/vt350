# SPIKE (vt350#224): the virtual printer with Kalico's MCU code built as a Linux process with simulated pins (the
# "virtual MCU"), in place of simulavr. Built FROM the virtual-printer image (Moonraker, Fluidd, nginx, prepare.py),
# so only the boards change. Build context: platform/virtualmcu.
#
#   docker build --build-arg VIRTUALPRINTER_IMAGE=virtual-printer:local -t virtual-mcu:spike platform/virtualmcu
#
# The board's source: pedrolamas/docker-kalico-virtual-mcu (repo MIT; its src/virtual files say GPL-3.0, as Kalico)
# at VMCU_SHA. Its install.sh copies src/virtual into Kalico and adds MACH_VIRTUAL to src/Kconfig; it changes no
# other Kalico file at this commit (the stepper.c "too far in past" patch was dropped in cf4f799 for its own timer.c).
# Kalico is the virtual-printer image's own commit (/opt/dicts/KALICO_SHA).
ARG VIRTUALPRINTER_IMAGE=virtual-printer:local
ARG VMCU_SHA=b9833beb230ccafd9763e160fa90a318acbc2772
ARG DEBIAN_SNAPSHOT=20261120T000000Z

FROM ${VIRTUALPRINTER_IMAGE} AS vp

FROM python:3.12-slim-bookworm@sha256:77ef0923e54ba27cd858ab39addb22d0e6cddb22165b8618429c9065dbf3fe68 AS build
ARG DEBIAN_SNAPSHOT
ARG VMCU_SHA
COPY --from=vp /usr/local/sbin/apt_snapshot.sh /usr/local/sbin/
RUN sh /usr/local/sbin/apt_snapshot.sh "$DEBIAN_SNAPSHOT" \
 && apt-get update \
 && apt-get install -y --no-install-recommends \
        git=1:2.39.5-0+deb12u3 ca-certificates=20250419~deb12u2 make=4.3-4.1 gcc=4:12.2.0-3 \
        libc6-dev=2.36-9+deb12u14 \
 && rm -rf /var/lib/apt/lists/*
COPY --from=vp /opt/dicts/KALICO_SHA /src/KALICO_SHA
RUN sha=$(cat /src/KALICO_SHA) \
 && git init -q /src/kalico \
 && git -C /src/kalico fetch -q --depth 1 https://github.com/KalicoCrew/kalico.git "$sha" \
 && git -C /src/kalico checkout -q --detach FETCH_HEAD \
 && test "$(git -C /src/kalico rev-parse HEAD)" = "$sha"
RUN git init -q /src/vmcu \
 && git -C /src/vmcu fetch -q --depth 1 https://github.com/pedrolamas/docker-kalico-virtual-mcu.git "$VMCU_SHA" \
 && git -C /src/vmcu checkout -q --detach FETCH_HEAD \
 && test "$(git -C /src/vmcu rev-parse HEAD)" = "$VMCU_SHA"
RUN sh /src/vmcu/klipper/virtual-mcu/install.sh /src/kalico \
 && test -z "$(git -C /src/kalico status --porcelain --untracked-files=no | grep -v ' src/Kconfig$')" \
 && cp /src/vmcu/klipper/virtual.config /src/kalico/.config \
 && make -C /src/kalico -s olddefconfig \
 && grep -qx CONFIG_MACH_VIRTUAL=y /src/kalico/.config \
 && make -C /src/kalico -s -j"$(nproc)" \
 && mkdir -p /out \
 && cp /src/kalico/out/klipper.elf /src/kalico/out/klipper.dict /src/kalico/.config /out/ \
 && cp /src/KALICO_SHA /out/KALICO_SHA && echo "$VMCU_SHA" > /out/VMCU_SHA

FROM vp
COPY --from=build /out/ /opt/virtualmcu/
COPY vmcu.py bench.py entrypoint.sh /opt/virtualmcu/
ENTRYPOINT ["/opt/virtualmcu/entrypoint.sh"]
