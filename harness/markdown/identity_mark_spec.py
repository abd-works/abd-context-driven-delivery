"""The identity mark a markdown line written before nodes were named by their paths may still carry: a reader takes the
line's words without it."""

from expects import equal, expect
from mamba import context, description, it

from harness.markdown.identity_mark import IdentityMark

_MARKED = "### (S) Author --> Register Agent Toolsets <!-- id:st-4k2p9x -->"
_PLAIN = "### (S) Author --> Register Agent Toolsets"

with description("a markdown line's old identity mark"):
    with context("that the line carries"):
        with it("should leave the line's words without it"):
            expect(IdentityMark(_MARKED).words).to(equal(_PLAIN))

        with it("should keep the line ending after the words"):
            expect(IdentityMark(_MARKED + "\n").unmarked).to(equal(_PLAIN + "\n"))

    with context("that the line does not carry"):
        with it("should leave the line's words as they are"):
            expect(IdentityMark(_PLAIN).words).to(equal(_PLAIN))

    with context("with another comment at the end of the line"):
        with it("should leave the comment in the line's words"):
            expect(IdentityMark("## Seam <!-- kept by hand -->").words).to(equal("## Seam <!-- kept by hand -->"))
