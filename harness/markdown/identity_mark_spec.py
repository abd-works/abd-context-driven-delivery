"""The identity mark a markdown line carries: a trailing comment naming the identity of the node the line writes, so a
node renamed in markdown is still known to be the node another format writes."""

from expects import equal, expect
from mamba import context, description, it

from harness.markdown.identity_mark import IdentityMark

_MARKED = "### (S) Author --> Register Agent Toolsets <!-- id:st-4k2p9x -->"
_PLAIN = "### (S) Author --> Register Agent Toolsets"

with description("a markdown line's identity mark"):
    with context("that the line carries"):
        with it("should be the identity it names"):
            expect(IdentityMark(_MARKED).identity).to(equal("st-4k2p9x"))

        with it("should leave the line's words without it"):
            expect(IdentityMark(_MARKED).words).to(equal(_PLAIN))

    with context("that the line does not carry"):
        with it("should name no identity"):
            expect(IdentityMark(_PLAIN).identity).to(equal(""))

        with it("should leave the line's words as they are"):
            expect(IdentityMark(_PLAIN).words).to(equal(_PLAIN))

    with context("with another comment at the end of the line"):
        with it("should name no identity"):
            expect(IdentityMark("## Seam <!-- kept by hand -->").identity).to(equal(""))

    with context("that is put on a line"):
        with it("should follow the line's words"):
            expect(IdentityMark(_PLAIN).on("st-4k2p9x")).to(equal(_MARKED))

        with it("should replace the identity the line carried"):
            expect(IdentityMark(_MARKED).on("st-000001")).to(equal(f"{_PLAIN} <!-- id:st-000001 -->"))

        with it("should keep the line ending"):
            expect(IdentityMark(_PLAIN + "\n").on("st-4k2p9x")).to(equal(_MARKED + "\n"))

        with it("should leave the line as it is for no identity"):
            expect(IdentityMark(_PLAIN).on("")).to(equal(_PLAIN))
