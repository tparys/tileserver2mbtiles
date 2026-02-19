#!/bin/bash

find . -name '*.png' -exec pngcheck -q {} +
