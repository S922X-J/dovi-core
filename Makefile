# SPDX-License-Identifier: GPL-2.0-only OR MIT
CC ?= cc
CFLAGS ?= -std=c11 -O2 -Wall -Wextra -Werror -Wshadow -pedantic -Iinclude
LDFLAGS ?=

UNAME_S := $(shell uname -s)
ifeq ($(UNAME_S),Darwin)
  SHLIB := build/libdovi_clean.dylib
  SHFLAGS := -dynamiclib -fPIC
else
  SHLIB := build/libdovi_clean.so
  SHFLAGS := -shared -fPIC
endif

SRCS := src/dovi_rpu.c src/dovi_ctrl.c src/dovi_hdr10plus.c
HDRS := include/dovi_abi.h include/dovi_rpu.h include/dovi_ctrl.h include/dovi_hdr10plus.h

.PHONY: all test clean

all: $(SHLIB) build/dovi_selftest

build:
	mkdir -p build

$(SHLIB): $(SRCS) $(HDRS) | build
	$(CC) $(CFLAGS) $(SHFLAGS) -o $@ $(SRCS) $(LDFLAGS)

build/dovi_selftest: tests/dovi_selftest.c $(SRCS) $(HDRS) | build
	$(CC) $(CFLAGS) -o $@ tests/dovi_selftest.c $(SRCS) $(LDFLAGS)

test: build/dovi_selftest
	./build/dovi_selftest

clean:
	rm -rf build
