{
  description = "nix";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/25.05";

  outputs = { nixpkgs, ... }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs { inherit system; };
    in {
      devShells.${system}.default = pkgs.mkShell {
        packages = [
          pkgs.python3
          pkgs.uv
          pkgs.wget
          pkgs.nodejs_20
        ];
        
        shellHook = ''
         export PS1="(nix-$(basename "$PWD")) $PS1"
        '';
      };
    };
}
