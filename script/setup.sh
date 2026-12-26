#!/usr/bin/env bash

#-------------------------------------------------------------
# Install SVUT from https://github.com/dpretet/svut if missing
#-------------------------------------------------------------
install_svut() {
    if [[ ! $(type svutRun) ]];
    then
        svut_dir="$DIR/.svut"
        if [[ ! -d $svut_dir ]]; then
            echo "INFO: Install SVUT (https://github.com/dpretet/svut)"
            git clone "https://github.com/dpretet/svut.git" "$svut_dir"
        fi
        echo "INFO: Enable SVUT in PATH"
        export PATH=$svut_dir/:$PATH
    fi
}

install_package() {
    local brew_package="$1"
    local apt_package="$2"
    local os

    os="$(uname -s)"

    case "$os" in
        Darwin)
            if ! command -v brew >/dev/null 2>&1; then
                printf 'ERROR: Homebrew is required to install %s on macOS\n' \
                    "$brew_package" >&2
                return 1
            fi
            brew install "$brew_package"
            ;;
        Linux)
            if ! command -v apt-get >/dev/null 2>&1; then
                printf 'ERROR: apt-get is required to install %s on Linux\n' \
                    "$apt_package" >&2
                return 1
            fi
            if command -v sudo >/dev/null 2>&1; then
                sudo apt-get update
                sudo apt-get install -y "$apt_package"
            else
                apt-get update
                apt-get install -y "$apt_package"
            fi
            ;;
        *)
            printf 'ERROR: Unsupported OS for package installation: %s\n' "$os" >&2
            return 1
            ;;
    esac
}

# Install Verilator.
install_verilator() {
    if ! command -v verilator >/dev/null 2>&1; then
        install_package verilator verilator || return $?
        verilator -V
    fi
}

# Install Icarus Verilog.
install_icarus() {
    if ! command -v iverilog >/dev/null 2>&1; then
        install_package icarus-verilog iverilog || return $?
        iverilog -V
    fi
}

# Install Yosys.
install_yosys() {
    if ! command -v yosys >/dev/null 2>&1; then
        install_package yosys yosys || return $?
        yosys --version
    fi
}
