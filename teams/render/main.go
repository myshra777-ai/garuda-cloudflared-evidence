// Command render runs Garuda Teams' own brief code (internal/brief at the
// pinned commit) on a payload and a CODEOWNERS file, offline. It stands in for
// the hosted POST /api/v1/briefs handler: the GitHub check run and PR comment
// it would post are written to stdout instead.
package main

import (
	"fmt"
	"os"

	"github.com/myshra777-ai/garuda-teams/internal/brief"
)

func main() {
	if len(os.Args) != 4 {
		fmt.Fprintln(os.Stderr, "usage: render <repo> <payload.json> <CODEOWNERS>")
		os.Exit(2)
	}
	f, err := os.Open(os.Args[2])
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	p, err := brief.Decode(f)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	co, err := os.ReadFile(os.Args[3])
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	b := brief.New(os.Args[1], p, brief.ParseCodeOwners(co))
	fmt.Printf("CHECK RUN  title=%q conclusion=%s\n\n", b.Title(), b.Conclusion())
	fmt.Println(b.CheckSummary())
	fmt.Println("\n---- PR COMMENT ----")
	fmt.Println(b.Comment("(local run: no check URL)"))
}
