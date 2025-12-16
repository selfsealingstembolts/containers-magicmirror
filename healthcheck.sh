#!/usr/bin/bash

/usr/bin/curl --silent --head --fail http://127.0.0.1:${HTTP_PORT} || exit 1
