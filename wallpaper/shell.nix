{ pkgs ? import <nixpkgs> {} }:
pkgs.mkShell {
  packages = [
    pkgs.stdenv.cc
    pkgs.ffmpeg-headless
    (pkgs.python314.withPackages (p: [ p.numpy p.pillow p.opencv4 p.scipy ]))
  ];
}
