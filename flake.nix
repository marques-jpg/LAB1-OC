{
  description = "Ambiente de desenvolvimento para o Laboratorio 1 de Organizacao de Computadores (LEIC)";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  };

  outputs = { self, nixpkgs }:
    let
      supportedSystems = [ "x86_64-linux" "aarch64-linux" ];
      forEachSupportedSystem = f: nixpkgs.lib.genAttrs supportedSystems (system: f {
        pkgs = import nixpkgs { inherit system; };
      });
    in
    {
      devShells = forEachSupportedSystem ({ pkgs }: {
        default = pkgs.mkShell {
          packages = with pkgs; [
            gcc
            gnumake
            (python3.withPackages (ps: with ps; [
              matplotlib
            ]))
            util-linux    # fornece lscpu
            ripes         # simulador RISC-V para o Exercicio 3 (binario Ripes)
            poppler-utils # utilitarios PDF
          ];

          shellHook = ''
            alias ripes="Ripes"
            echo "=================================================="
            echo "Ambiente de OC - Laboratorio 1 (LEIC) ativo!"
            echo "Ferramentas: gcc, make, python3 (c/ matplotlib), lscpu, Ripes"
            echo "=================================================="
          '';
        };
      });
    };
}
