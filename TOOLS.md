# Tools

All computations ran on one workstation: AMD Ryzen 9 9900X (12 cores, 24 threads), 45 GiB RAM,
Ubuntu (Linux 7.0.0), November–December 2026.

| Tool | Version | How to obtain the same binary | SHA-256 of the binary used |
|---|---|---|---|
| kissat | 4.0.4, git `8af8e56f174b778aef3aa45af9f739b2a5f492c2` (2025-10-16) | `./configure && make` in https://github.com/arminbiere/kissat | `c24b795d9950657085803136f35cef920b6ca73e803cd42208ee4daa17592c48` |
| drat-trim | git `2e3b2dc0ecf938addbd779d42877b6ed69d9a985` (2024-11-25) | `gcc -O2 drat-trim.c -o drat-trim` with GCC 15.2.0 (Ubuntu 15.2.0-16ubuntu1). This command reproduces the binary used, byte for byte. The repository's own Makefile (`-std=c99`) does not compile with GCC 15 | `92bf19b6e2173516cb6f42fa097e69e7ec5ee12085638b7594ec1f6a12f6aede` |
| CLAASP | git `f2239d639ae5c4a013947ce9121c6f4464584758`, unmodified | https://github.com/Crypto-TII/claasp | — |
| Sage stub | 54 lines, `ballet/claasp-glue/sagestub/` | CLAASP imports a few Sage names; the stub provides them so that CLAASP runs without Sage. The model checks in `ballet/model-check/` check the clauses CLAASP produces under this stub | — |
| Python | 3.14.4; PySAT 1.9.dev20 (model and coverage checks) | | — |

Not trusted: the SAT solver. Only the DRAT proof counts, so the `kissat` version plays no role in the correctness of a verified instance.
Trusted: `drat-trim` (not formally verified), the CNF generators, and the arguments listed in the report's section "What is trusted".
