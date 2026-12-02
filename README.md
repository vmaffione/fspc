fspc
====

An FSP (Finite State Process) compiler + an LTS (Labeled Transition System) analysis tool.

## Building from source

The executable is named `fspcc`. The checkout includes a standalone build
file at `src/Makefile.manual`; use it explicitly because there is no generated
`Makefile` or `configure` script in the repository.

Requirements: a C++11 compiler, Make, GNU Bison 3.x, Flex, Python 3, and
ncurses headers and library. Autoconf and Automake are not needed for this route.

### macOS

Install the Xcode Command Line Tools if you do not already have a compiler:

```sh
xcode-select --install
```

Install a current Bison using Homebrew. Apple's `/usr/bin/bison` is too old;
the system-provided Make, Flex, and ncurses are sufficient.

```sh
brew install bison
```

Python 3 must also be available as `python3` (`brew install python` if needed).
From the repository root, build and check the version:

```sh
make -C src -f Makefile.manual BISON="$(brew --prefix bison)/bin/bison"
./src/fspcc -v
```

### Linux

On Debian/Ubuntu, install the build dependencies and compile:

```sh
sudo apt-get install build-essential bison flex python3 libncurses-dev
make -C src -f Makefile.manual
./src/fspcc -v
```

### Tests and use

Run the included regression suite from `src`:

```sh
cd src
bash tests/test.sh
python3 tests/numeric-labels.py ./fspcc
```

From the repository root, compile an FSP model with:

```sh
./src/fspcc -i path/to/model.fsp -o model.lts
```

For subsequent builds, repeat the build command above. To remove object files
and the executable before rebuilding, use `make -C src -f Makefile.manual clean`.
The older grammar produces Bison deprecation/conflict warnings, and the C++
sources produce some compiler warnings; these do not prevent the tested build.

## Numeric action labels

Standalone bracketed action labels are supported alongside named labels:

```fsp
BISTABLE = (trigger -> [1] -> trigger -> [0] -> BISTABLE).
P = ([i:0..2] -> [i+1] -> P).
```

Use `[i]` for an FSP variable, without a dollar sign. Expressions, constants,
parameters, and ranges use the same rules as indices on named actions.
Numeric actions also work in sets, relabeling, hiding, and parallel composition.
Like existing indexed actions (`value[1]` becomes `value.1`), bracketed labels
are stored as decimal components: `[1]` becomes `1`, and `[1][2]` becomes `1.2`.
The compiled LTS format is unchanged.

When a numeric process prefix immediately follows `forall` indices, parentheses
can be needed to distinguish the prefix from further replication indices:

```fsp
A = (a -> A).
||PAIRS = forall[i:0..1][j:0..1] ([i][j]:A).
```



NAME
       fspc - An FSP compiler and LTS analysis tool


SYNOPSIS
       fspcc [-dpgasvh] [-P PROCESS] [-S FILE] [-D NUM] -i FILE [-o FILE]
       fspcc [-dpgasvh] [-P PROCESS] [-S FILE] [-D NUM] -l FILE


DESCRIPTION
       This  command  invokes  an  Finite  State  Process  (FSP)  compiler and a
       Labelled Transition System (LTS) analysis tool.

       The FSP language can be used to model concurrent  systems,  e.g.   multi-
       threaded/multi-process  applications. An FSP model can be compiled into a
       graph-based representation using an FSP compiler:  each  FSP  process  is
       transformed into an equivalent LTS.

       An LTS analysis tool is then able to:

             -   detect  concurrency  problems  in  the  concurrent system (e.g.
                 deadlock, starvation)

             -   show that certain properties (or assertions) hold on  the  con‐
                 current system

             -   run a simulation (animation) of the concurrent system, in order
                 to gain confidence on the model

       When invoked in the first form, you use the -i option to specify an input
       file containing FSP definitions. The tool will compile all the FSP models
       and produce an output file containing the corresponding compiled LTSs.

       When invoked in the second form, you use the -l option to specify a  file
       containing  a set of compiled LTSs, in order to use the LTS analysis tool
       without compiling again.



OPTIONS
       -i PATHNAME
          Specifies an input file pathname containing FSP  definitions  to  com‐
          pile.


       -o PATHNAME
          Specifies  the output file pathname where compiled LTSs are stored. If
          this option is not specified, the default output file  name  is  'out‐
          put.lts'.


       -l PATHNAME
          Specifies the input file pathname containing compiled LTSs.


       -d
          Runs  deadlock/error  analysis  on every compiled LTS. A list of dead‐
          locks/errors will be printed on the standard output. If there  are  no
          such problems, no output is produced.


       -p
          Runs  all  the specified progress checks on every compiled LTS. A list
          of progress violations will be printed  on  the  standard  output.  If
          there are no such problems, no output is produced.


       -g
          Outputs  a  GraphViz  representation  file corrisponding to every LTS.
          For each process named 'P', a file called 'P.gv' is created.


       -P PROCESS
          Restricts -d, -p, -g, and -a to the exact compiled process name.
          Compilation and the saved LTS still include all processes. Quote
          parameterized instance names, for example -P 'WORKER(3)'.

          Example: fspcc -dp -P FIELD -l field.ltsc

       -a
          The same as -dpg.


       -s
          Runs an LTS analysis interactive shell. The shell is run after  compi‐
          lation (if any).


       -S PATHNAME
          Runs  the LTS analysis script specified by the pathname. The script is
          run after the compilation (if any) but before invoking the interactive
          shell (when -s is specified).


       -D NUMBER
          Specifies  the  maximum accepted depth for process references. This is
          mainly useful to avoid problems with  poorly  written  recursive  pro‐
          cesses.   Example  of a problematic process, which causes unterminated
          recursion:

              P(K=3) = if (K == 0) then END else P(K-1);P(K-2);END.


       -v
          Show versioning information.


       -h
          Show the help.



EXAMPLES
       Here is a simple example of FSP input file (say in.fsp):

           P = (a->b->P|c->d->END).
           Q = (t[i:1..2]-> (when (i>1) u->Q | v->Q)).
           ||C = (P || Q).

       Compile these FSP models and store the result into 'out.lts'

           fspcc -i in.fsp -o out.lts

       Now run all the analysis and produce GraphViz representations

           fspcc -a -l out.lts

       Alternatively, you can do the same thing with just one command

           fspcc -a -i in.fsp -o out.lts

       To launch an interactive shell

           fspcc -s -i in.fsp

       or, from a compiled LTS file

           fspcc -s -l out.lts



AUTHOR
       Written by Vincenzo Maffione.


REPORTING BUGS
       Please report fspcc bugs to v.maffione@gmail.com.
       See fspcc project homepage: <http://www.bitbucket.org/vmaffione/fspc>


COPYRIGHT
       Copyright © 2013 Vincenzo Maffione.  License GPLv3+: GNU GPL version 3 or
       later <http://gnu.org/licenses/gpl.html>.
       This is free software: you are free to change and redistribute it.  There
       is NO WARRANTY, to the extent permitted by law.

