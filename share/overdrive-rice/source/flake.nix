{
  description = "OVERDRIVE — coordinated Bash, Kitty, Fastfetch and Plasma themes";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  outputs = { self, nixpkgs }:
    let
      systems = nixpkgs.lib.genAttrs [ "x86_64-linux" "aarch64-linux" ];
    in {
      packages = systems (system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
          rice = pkgs.stdenvNoCC.mkDerivation {
            pname = "overdrive-rice";
            version = "1.0.0";
            src = ./.;
            nativeBuildInputs = [ pkgs.makeWrapper ];
            installPhase = ''
              app=$out/share/overdrive-rice
              wp=$out/share/plasma/wallpapers/org.nixos.overdrive
              mkdir -p "$app" "$wp/contents/"{ui,config} $out/bin
              cp rice.py intro.py init.bash "$app/"
              cp metadata.json "$wp/"
              cp main.qml "$wp/contents/ui/"
              cp main.xml "$wp/contents/config/"
              makeWrapper ${pkgs.python3}/bin/python3 $out/bin/rice \
                --add-flags "$app/rice.py" \
                --prefix PATH : ${pkgs.lib.makeBinPath [ pkgs.fastfetch pkgs.oh-my-posh pkgs.systemd pkgs.procps ]}
            '';
          };
        in {
          inherit rice;
          default = pkgs.symlinkJoin {
            name = "overdrive-rice";
            paths = [ rice pkgs.oh-my-posh pkgs.fastfetch pkgs.nerd-fonts.jetbrains-mono ];
          };
        });
    };
}
