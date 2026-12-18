{
  description = "Pinned user-local CLI tools for Arch; never replace Plasma or GPU drivers";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11";

  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs { inherit system; };
      # Keep the prompt renderer identical to the version already verified here.
      posh = pkgs.stdenvNoCC.mkDerivation {
        pname = "oh-my-posh";
        version = "24.11.4";
        src = pkgs.fetchurl {
          url = "https://github.com/JanDeDobbeleer/oh-my-posh/releases/download/v24.11.4/posh-linux-amd64";
          hash = "sha256-hiSGapSBvN3a/3hVgkVZ54GI1Zg51yL3eY0v54pmVtc=";
        };
        dontUnpack = true;
        dontStrip = true;
        installPhase = ''
          runHook preInstall
          install -Dm755 "$src" "$out/bin/oh-my-posh"
          runHook postInstall
        '';
        doInstallCheck = true;
        installCheckPhase = ''
          test "$("$out/bin/oh-my-posh" version)" = 24.11.4
        '';
      };
      tools = with pkgs; [
        bat btop direnv eza fd fzf jq just ripgrep zoxide uv
        nix-output-monitor nixfmt nil shellcheck shfmt
        cmake ninja gnumake pkg-config python3 git delta
        binutils file strace stress-ng
      ] ++ [ posh ];
    in {
      packages.${system} = {
        default = pkgs.buildEnv {
          name = "zero-cli-tools";
          paths = tools;
          pathsToLink = [ "/bin" "/share" "/etc" ];
        };
        oh-my-posh = posh;
      };
      devShells.${system}.default = pkgs.mkShell {
        name = "zero-native-dev";
        packages = with pkgs; [
          gcc gdb clang-tools cmake ninja gnumake pkg-config
          git python3 uv just binutils file strace
        ];
        shellHook = ''
          printf '\033[38;2;183;132;255mZERO native dev\033[0m · GCC / GDB / clangd / CMake / Ninja\n'
        '';
      };
      formatter.${system} = pkgs.nixfmt;
      checks.${system}.prompt-version = posh;
    };
}
