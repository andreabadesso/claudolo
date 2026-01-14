{
  description = "Claudolo - Virtual environment for Claude Code";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    flake-utils.url = "github:numtide/flake-utils";
  };

  outputs = { self, nixpkgs, flake-utils }:
    flake-utils.lib.eachDefaultSystem (system:
      let
        pkgs = nixpkgs.legacyPackages.${system};

        pythonEnv = pkgs.python311.withPackages (ps: with ps; [
          typer
          rich
        ]);
      in
      {
        devShells.default = pkgs.mkShell {
          packages = [
            pythonEnv
          ];

          shellHook = ''
            export PYTHONPATH="$PWD/src:$PYTHONPATH"

            # Create claudolo wrapper
            mkdir -p .direnv/bin
            cat > .direnv/bin/claudolo << 'EOF'
#!/usr/bin/env bash
exec python -m claudolo.cli "$@"
EOF
            chmod +x .direnv/bin/claudolo
            export PATH="$PWD/.direnv/bin:$PATH"

            echo "claudolo dev environment loaded"
            echo "Make sure Docker is running!"
          '';
        };

        packages.default = pkgs.python311Packages.buildPythonApplication {
          pname = "claudolo";
          version = "0.1.0";
          src = ./.;
          format = "pyproject";

          nativeBuildInputs = [
            pkgs.python311Packages.hatchling
          ];

          propagatedBuildInputs = with pkgs.python311Packages; [
            typer
            rich
          ];
        };
      }
    );
}
