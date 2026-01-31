{
  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/25.05";
  };

  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs {
        inherit system;
      };
    in
    {
      devShells.${system}.default = pkgs.mkShell {
        packages = [
          pkgs.python312
          pkgs.uv
          pkgs.wget
          pkgs.nodejs_20
          pkgs.stdenv.cc.cc.lib
        ];

        # 👇 This is what fixes libstdc++.so.6
        LD_LIBRARY_PATH = pkgs.lib.makeLibraryPath [
          pkgs.stdenv.cc.cc.lib
        ];

        shellHook = ''
          export PS1="(nix-$(basename "$PWD")) $PS1"
        '';
      };
    };
}
