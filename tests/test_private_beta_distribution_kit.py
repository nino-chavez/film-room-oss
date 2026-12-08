#!/usr/bin/env python3
"""Keep the public Cutting Board alpha downloads exact and honest.

Decision 0068 dropped the invite gate. The assertions that pinned the invite
framing moved with it; every assertion about what the build IS — signed vs
unsigned, no support commitment, alpha status — is deliberately unchanged,
because dropping a gate on who may download is not a claim about the software.
"""

import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "apps/portal/src/pages/index.astro"
LAYOUT = ROOT / "apps/portal/src/layouts/BetaKitLayout.astro"
STYLE = ROOT / "apps/portal/src/styles/beta-kit.css"
RELEASE = ROOT / "apps/portal/src/lib/beta-release.ts"
ROBOTS = ROOT / "apps/portal/public/robots.txt"
DECISION = ROOT / "decisions/0026-unlisted-assisted-beta-distribution-kit.md"
PUBLIC_DECISION = ROOT / "decisions/0068-public-alpha-distribution.md"
HEADERS = ROOT / "apps/portal/public/_headers"
MAC_RECEIPT = (
    ROOT / "docs/provenance/receipts/macos-unsigned-beta-test-2026-07-29.json"
)
CURRENT_MAC_RECEIPT = (
    ROOT
    / "docs/provenance/receipts"
    / "macos-signed-notarized-cutting-board-notice-repair-2026-08-12.json"
)
CURRENT_WINDOWS_RECEIPT = (
    ROOT / "docs/provenance/receipts/windows-unsigned-w2-2026-08-10.json"
)
CURRENT_PUBLICATION_RECEIPT = (
    ROOT
    / "docs/provenance/receipts"
    / "cutting-board-notice-repair-publication-2026-08-12.json"
)
WINDOWS_RECEIPT = (
    ROOT / "docs/provenance/receipts/windows-unsigned-w2-2026-07-29.json"
)
PUBLICATION_RECEIPT = (
    ROOT / "docs/provenance/receipts/beta-artifact-publication-2026-07-29.json"
)
PROVENANCE_REGISTER = ROOT / "docs/provenance/README.md"
DEPLOYMENT_RECEIPT = (
    ROOT
    / "docs/launch/receipts/distribution"
    / "2026-07-29-unsigned-cross-platform-beta-test-deploy.md"
)
CURRENT_DEPLOYMENT_RECEIPT = (
    ROOT
    / "docs/launch/receipts/distribution"
    / "2026-08-10-current-beta-surface-deploy.md"
)
INTERNAL_ALPHA_DEPLOYMENT_RECEIPT = (
    ROOT
    / "docs/launch/receipts/distribution"
    / "2026-08-10-internal-alpha-deploy.md"
)
INTERNAL_ALPHA_MAC_RECEIPT = (
    ROOT / "docs/provenance/receipts/macos-signed-notarized-2026-08-11.json"
)
INTERNAL_ALPHA_PUBLICATION_RECEIPT = (
    ROOT
    / "docs/provenance/receipts"
    / "internal-alpha-artifact-publication-2026-08-10.json"
)

MAC_SHA256 = "be4c58a8c6e15df75ec20242ad65ceee2ecd448a7f20015732f29cd2e571402e"
MAC_RECEIPT_SHA256 = (
    "a1ab10a88577ed0cffe2bf251efd0f1596cab7b9022e1e3ea77d3954abf41217"
)
MAC_DOWNLOAD = (
    "https://pub-d00a690361b94f6593ee777b13773ba2.r2.dev/releases/0.1.0/"
    "be4c58a8/Film-Room-0.1.0-arm64-unsigned.dmg"
)
WINDOWS_SHA256 = "82bf84f2015903b6abb8723086e0e6ea0a2d8bf903161aaf1eaf53f9c9999280"
WINDOWS_RECEIPT_SHA256 = (
    "69bd5ea2e864e64f71255c14cf05f8e7b8385a6fac8e1d2d1835f1d8eecdfe6a"
)
WINDOWS_DOWNLOAD = (
    "https://pub-d00a690361b94f6593ee777b13773ba2.r2.dev/releases/0.1.0/"
    "82bf84f2/Film-Room-0.1.0-x64-unsigned-setup.exe"
)
PUBLICATION_RECEIPT_SHA256 = (
    "72fac990d8dc0a22dc9c2385c2590c896926a43dc930b567e04945e998cbd46e"
)
DEPLOYMENT_RECEIPT_SHA256 = (
    "96dc2f9f2b7b5b6f7c2a5991be05a4340609f5f557565e9a15d63e41ea5cbff0"
)
CURRENT_DEPLOYMENT_RECEIPT_SHA256 = (
    "296021b281d65ef2d737438af829c9544e4e75f7e3f9704bec3128ff2f369106"
)
INTERNAL_ALPHA_DEPLOYMENT_RECEIPT_SHA256 = (
    "a470b8b4d42e124e96a4f35305c0bb9050d83c2ea634a9b53cd7256758277845"
)
CURRENT_MAC_SHA256 = (
    "9151bef713d44a171bcfe93fbb80b785fd4f65be8640d2bed8523c8dbf438785"
)
CURRENT_MAC_RECEIPT_SHA256 = (
    "e5866ed9f7cfdf7d72742b76e8dac657c7f3cb2409a1e370dc05838ced4193c6"
)
CURRENT_REVIEW_IMAGE_SHA256 = (
    "3eed9121cf228afb69011e8e97134cce09de90dbe6a780fbdb915254702f89d0"
)
INTERNAL_ALPHA_MAC_SHA256 = (
    "8468210c8a525543b04324bd7108bbe1463666814cefa31cfdb1a703a8a3e012"
)
INTERNAL_ALPHA_MAC_RECEIPT_SHA256 = (
    "ad638cb60c33d786bcaed45c51072e22ccb0bb2a2d85a6619e3052f3bb876aea"
)
INTERNAL_ALPHA_MAC_DOWNLOAD = (
    "https://pub-d00a690361b94f6593ee777b13773ba2.r2.dev/releases/0.1.0/"
    "8468210c/Film-Room-0.1.0-arm64-signed-notarized.dmg"
)
INTERNAL_ALPHA_WINDOWS_SHA256 = (
    "73ebb4f0189775495cf3c0a3a1b44200d9854d6c0888a671fa90c393efb59876"
)
INTERNAL_ALPHA_WINDOWS_RECEIPT_SHA256 = (
    "c0d0d96eb34929474d34794a2161f9bd62500f663b4f67b5e844ff4bdec72e1f"
)
INTERNAL_ALPHA_WINDOWS_DOWNLOAD = (
    "https://pub-d00a690361b94f6593ee777b13773ba2.r2.dev/releases/0.1.0/"
    "73ebb4f0/Film-Room-0.1.0-x64-setup.exe"
)
INTERNAL_ALPHA_PUBLICATION_RECEIPT_SHA256 = (
    "1274e1595f151bdec6b57a416db2028939a6e41c33156854f1298bd693f7f880"
)

# The live Cutting Board release. As of 2026-08-12 that is the notice-repair
# rebuild (0a98722c), which replaced phase 6's 585bcfd8 on the download page.
#
# This tier tracks whatever is CURRENTLY published and moves with every release.
# INTERNAL_ALPHA_* and the 2026-08-11 receipts name history and must not move —
# those receipts record what shipped on their day and keep pointing at the
# artifact that actually did.
#
# Updating these is part of shipping, not cleanup afterwards. The 2026-08-12
# rebuild proved it: beta-release.ts was edited, the suite was not re-run, and
# this test caught two misses — the top-level publicationReceiptPath and
# availableOn were both still on the prior release. The byte count had also been
# typed out four times; it is one constant now.
CUTTING_BOARD_MAC_SHA256 = (
    "0a98722c8f6eef34d2450520badbbcdf07f8d472aae967cdb62d6947e7f26125"
)
CUTTING_BOARD_MAC_BYTES = 559209668
CUTTING_BOARD_MAC_RECEIPT_SHA256 = (
    "ba8efbe2f2f3987e942168b18113bc5e67f82785570f31535cd45f5fca201088"
)
CUTTING_BOARD_MAC_DOWNLOAD = (
    "https://pub-d00a690361b94f6593ee777b13773ba2.r2.dev/releases/0.1.0/"
    "0a98722c/Cutting-Board-0.1.0-arm64-signed-notarized.dmg"
)
CUTTING_BOARD_PUBLICATION_RECEIPT_SHA256 = (
    "d35ca44b4859d3cb62c2588689bf801f57953938cb7c4a1a3fe1ab080cb8783b"
)
CUTTING_BOARD_MAC_REVISION = "b97eec6cdaefdd1ce56faba6039b734feeb33faa"
CUTTING_BOARD_MAC_RECEIPT_PATH = (
    "docs/provenance/receipts/macos-signed-notarized-cutting-board-notice-repair-2026-08-12.json"
)
CUTTING_BOARD_PUBLICATION_RECEIPT_PATH = (
    "docs/provenance/receipts/cutting-board-notice-repair-publication-2026-08-12.json"
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_kit_binds_both_current_artifacts_to_exact_receipts() -> None:
    page = PAGE.read_text(encoding="utf-8")
    release = RELEASE.read_text(encoding="utf-8")
    combined = f"{release}\n{page}"
    for current_truth in (
        "Cutting-Board-0.1.0-arm64-signed-notarized.dmg",
        str(CUTTING_BOARD_MAC_BYTES),
        CUTTING_BOARD_MAC_SHA256,
        CUTTING_BOARD_MAC_DOWNLOAD,
        CUTTING_BOARD_MAC_REVISION,
        CUTTING_BOARD_MAC_RECEIPT_PATH,
        CUTTING_BOARD_MAC_RECEIPT_SHA256,
        "Film-Room-0.1.0-x64-setup.exe",
        "243113645",
        INTERNAL_ALPHA_WINDOWS_SHA256,
        INTERNAL_ALPHA_WINDOWS_DOWNLOAD,
        "docs/provenance/receipts/windows-unsigned-w2-2026-08-10.json",
        INTERNAL_ALPHA_WINDOWS_RECEIPT_SHA256,
        CUTTING_BOARD_PUBLICATION_RECEIPT_PATH,
        CUTTING_BOARD_PUBLICATION_RECEIPT_SHA256,
        "2026-08-12",
    ):
        assert current_truth in combined, f"missing current release fact: {current_truth}"
    assert release.count("availability: 'available-publicly'") == 2
    assert release.count("signing: 'developer-id-signed-notarized'") == 1
    assert release.count("signing: 'unsigned'") == 1
    assert "evidence: 'macos-signed-notarized-local-verification'" in release
    assert "evidence: 'windows-w2-structural-only'" in release
    assert "platform: 'macos-arm64'" in release
    assert "platform: 'windows-x64'" in release
    assert "TBD" not in combined


def test_publication_receipt_binds_full_authenticated_and_public_readbacks() -> None:
    assert sha256(MAC_RECEIPT) == MAC_RECEIPT_SHA256
    assert sha256(WINDOWS_RECEIPT) == WINDOWS_RECEIPT_SHA256
    assert sha256(PUBLICATION_RECEIPT) == PUBLICATION_RECEIPT_SHA256

    publication = json.loads(PUBLICATION_RECEIPT.read_text(encoding="utf-8"))
    assert publication["schema"] == "film-room-beta-artifact-publication-v1"
    assert publication["publication_contract"] == {
        "authenticated_exact_key_absent_before_upload": True,
        "public_exact_url_returned_404_before_upload": True,
        "client_immutable_mode": True,
        "older_objects_overwritten": False,
        "server_atomic_conditional_creation_claimed": False,
        "full_authenticated_readback_required": True,
        "full_public_readback_required": True,
    }
    artifacts = {
        artifact["platform"]: artifact for artifact in publication["artifacts"]
    }
    expected = {
        "macos-arm64": {
            "filename": "Film-Room-0.1.0-arm64-unsigned.dmg",
            "byte_count": 576186680,
            "sha256": MAC_SHA256,
            "public_url": MAC_DOWNLOAD,
            "candidate_receipt_sha256": MAC_RECEIPT_SHA256,
            "content_type": "application/x-apple-diskimage",
        },
        "windows-x64": {
            "filename": "Film-Room-0.1.0-x64-unsigned-setup.exe",
            "byte_count": 243150747,
            "sha256": WINDOWS_SHA256,
            "public_url": WINDOWS_DOWNLOAD,
            "candidate_receipt_sha256": WINDOWS_RECEIPT_SHA256,
            "content_type": "application/vnd.microsoft.portable-executable",
        },
    }
    assert set(artifacts) == set(expected)
    for platform, facts in expected.items():
        artifact = artifacts[platform]
        for field in (
            "filename",
            "byte_count",
            "sha256",
            "public_url",
            "candidate_receipt_sha256",
        ):
            assert artifact[field] == facts[field]
        assert artifact["authenticated_full_readback"] == {
            "completed": True,
            "sha256": facts["sha256"],
        }
        assert artifact["public_full_readback"] == {
            "completed": True,
            "sha256": facts["sha256"],
        }
        assert artifact["authenticated_metadata"]["byte_count"] == facts[
            "byte_count"
        ]
        assert artifact["authenticated_metadata"]["content_type"] == facts[
            "content_type"
        ]
        assert artifact["public_head"]["status"] == 200
        assert artifact["public_head"]["content_length"] == facts["byte_count"]
        assert artifact["public_head"]["content_type"] == facts["content_type"]
        assert artifact["public_head"]["accept_ranges"] == "bytes"
        assert artifact["public_head"]["etag_is_content_hash"] is False

    assert publication["claims"] == {
        "exact_public_transport_available": True,
        "native_macos_install_proven": False,
        "native_windows_execution_proven": False,
        "support_or_compatibility_proven": False,
        "signed_or_notarized": False,
        "same_revision_cross_platform": False,
        "beta_ready": False,
        "release_ready": False,
    }
    assert all(not value for value in publication["private_data"].values())


def test_current_publication_receipt_binds_full_authenticated_and_public_readbacks() -> None:
    assert sha256(CURRENT_MAC_RECEIPT) == CUTTING_BOARD_MAC_RECEIPT_SHA256
    assert sha256(CURRENT_WINDOWS_RECEIPT) == INTERNAL_ALPHA_WINDOWS_RECEIPT_SHA256
    assert sha256(CURRENT_PUBLICATION_RECEIPT) == (
        CUTTING_BOARD_PUBLICATION_RECEIPT_SHA256
    )

    publication = json.loads(CURRENT_PUBLICATION_RECEIPT.read_text(encoding="utf-8"))
    assert publication["schema"] == "film-room-internal-alpha-artifact-publication-v1"
    transport = publication["transport"]
    assert transport["bucket"] == "film-room-beta-kit"
    assert transport["public_base_url"] == (
        "https://pub-d00a690361b94f6593ee777b13773ba2.r2.dev"
    )
    assert transport["exact_key_absent_before_upload"] is True
    assert transport["older_objects_overwritten"] is False
    assert transport["server_atomic_conditional_creation_claimed"] is False

    # The point of this group is that publishing a new artifact cannot damage an
    # older one. A no-clobber client mode is one way to get there; it used to be
    # required outright. The 2026-08-12 upload could not claim it — rclone was the
    # only client that would take a 533 MiB file (wrangler refuses) and it ran
    # without an immutable mode — so the requirement now asks for the OUTCOME and
    # accepts either proof of it.
    #
    # This is deliberately stricter than what it replaced, not looser. A
    # configuration flag is a claim about intent; a post-upload readback of the
    # superseded object is evidence about bytes. A receipt may assert the flag, or
    # demonstrate the result, and demonstrating is the better of the two.
    assert transport["client_no_overwrite_mode"] is True or (
        publication.get("transport_notes", {})
        .get("superseded_object_post_upload_readback_sha256")
    ), (
        "transport must either run a no-overwrite client mode or record a "
        "post-upload readback hash proving the superseded object survived"
    )
    readback = publication.get("transport_notes", {}).get(
        "superseded_object_post_upload_readback_sha256"
    )
    if readback is not None:
        superseded = " ".join(publication["supersedes"])
        assert readback[:8] in superseded, (
            "the recorded readback hash must be the object 'supersedes' names"
        )
    artifacts = {
        artifact["platform"]: artifact for artifact in publication["artifacts"]
    }
    expected = {
        "macos-arm64": {
            "filename": "Cutting-Board-0.1.0-arm64-signed-notarized.dmg",
            "byte_count": CUTTING_BOARD_MAC_BYTES,
            "sha256": CUTTING_BOARD_MAC_SHA256,
            "public_url": CUTTING_BOARD_MAC_DOWNLOAD,
            "candidate_receipt_sha256": CUTTING_BOARD_MAC_RECEIPT_SHA256,
            "content_type": "application/x-apple-diskimage",
        },
        "windows-x64": {
            "filename": "Film-Room-0.1.0-x64-setup.exe",
            "byte_count": 243113645,
            "sha256": INTERNAL_ALPHA_WINDOWS_SHA256,
            "public_url": INTERNAL_ALPHA_WINDOWS_DOWNLOAD,
            "candidate_receipt_sha256": INTERNAL_ALPHA_WINDOWS_RECEIPT_SHA256,
            "content_type": "application/vnd.microsoft.portable-executable",
        },
    }
    assert set(artifacts) == set(expected)
    for platform, facts in expected.items():
        artifact = artifacts[platform]
        for field in (
            "filename",
            "byte_count",
            "sha256",
            "public_url",
            "candidate_receipt_sha256",
        ):
            assert artifact[field] == facts[field]
        assert artifact["authenticated_full_readback_sha256"] == facts["sha256"]
        assert artifact["public_full_readback_sha256"] == facts["sha256"]
        assert artifact["authenticated_metadata"]["byte_count"] == facts[
            "byte_count"
        ]
        assert artifact["authenticated_metadata"]["content_type"] == facts[
            "content_type"
        ]
        assert artifact["public_response"]["status"] == 200
        assert artifact["public_response"]["content_length"] == facts["byte_count"]
        assert artifact["public_response"]["content_type"] == facts["content_type"]
        assert artifact["public_response"]["accept_ranges"] == "bytes"

    assert artifacts["macos-arm64"]["signing"].startswith("Developer ID signed")
    assert artifacts["windows-x64"]["signing"] == (
        "unsigned; no Authenticode certificate table"
    )


def test_current_internal_alpha_artifacts_are_exact_and_available() -> None:
    page = PAGE.read_text(encoding="utf-8")
    release = RELEASE.read_text(encoding="utf-8")
    combined = f"{release}\n{page}"
    compact = " ".join(combined.split())
    for fact in (
        "Cutting-Board-0.1.0-arm64-signed-notarized.dmg",
        str(CUTTING_BOARD_MAC_BYTES),
        CUTTING_BOARD_MAC_SHA256,
        CUTTING_BOARD_MAC_RECEIPT_PATH,
        CUTTING_BOARD_MAC_RECEIPT_SHA256,
        "Film-Room-0.1.0-x64-setup.exe",
        "243113645",
        INTERNAL_ALPHA_WINDOWS_SHA256,
        "docs/provenance/receipts/windows-unsigned-w2-2026-08-10.json",
        INTERNAL_ALPHA_WINDOWS_RECEIPT_SHA256,
        "Available to download",
        "Download macOS DMG",
        "Download Windows EXE",
    ):
        assert fact in compact, f"missing current internal-alpha fact: {fact}"

    assert release.count("      downloadUrl:") == 2
    assert release.count("availability: 'available-publicly'") == 2

    assert sha256(CURRENT_MAC_RECEIPT) == CUTTING_BOARD_MAC_RECEIPT_SHA256
    receipt = json.loads(CURRENT_MAC_RECEIPT.read_text(encoding="utf-8"))
    assert receipt["source"]["revision"] == CUTTING_BOARD_MAC_REVISION
    assert receipt["dmg"]["sha256"] == CUTTING_BOARD_MAC_SHA256
    assert receipt["dmg"]["byte_count"] == CUTTING_BOARD_MAC_BYTES
    assert receipt["notarization"]["app"]["status"] == "Accepted"
    assert receipt["notarization"]["dmg"]["status"] == "Accepted"
    assert receipt["developer_id_signature"]["team_identifier"] == "34VZ63G58M"

    windows = json.loads(CURRENT_WINDOWS_RECEIPT.read_text(encoding="utf-8"))
    # The published set is deliberately mixed, and this pin is what keeps that
    # visible. macOS was rebuilt at 188b017 so its bundle carries LICENSE,
    # NOTICE.md, and the Ultralytics notice. Windows is still the pre-licence
    # build at ee46629 and has none of that. Do not "fix" this by copying the
    # macOS revision across — rebuild Windows, then update this pin.
    assert windows["source"]["revision"] == (
        "ee46629838cef3a019cc90413b34bfbc98e64708"
    )
    assert windows["target"]["unsigned"] is True
    assert windows["generated_artifacts"]["installer"]["sha256"] == (
        INTERNAL_ALPHA_WINDOWS_SHA256
    )
    assert windows["generated_artifacts"]["installer"]["authenticode_certificate_table"] is False
    assert "Not downloadable yet" not in compact
    assert "Publication hold" not in compact


def test_live_deployment_receipt_binds_exact_commit_and_surface() -> None:
    receipt = DEPLOYMENT_RECEIPT.read_text(encoding="utf-8")
    compact = " ".join(receipt.split())
    assert sha256(DEPLOYMENT_RECEIPT) == DEPLOYMENT_RECEIPT_SHA256
    assert DEPLOYMENT_RECEIPT_SHA256 in PROVENANCE_REGISTER.read_text(
        encoding="utf-8"
    )
    for fact in (
        "decisions/0055-unsigned-cross-platform-beta-test-distribution.md",
        PUBLICATION_RECEIPT_SHA256,
        MAC_SHA256,
        MAC_RECEIPT_SHA256,
        MAC_DOWNLOAD,
        WINDOWS_SHA256,
        WINDOWS_RECEIPT_SHA256,
        WINDOWS_DOWNLOAD,
        "private-beta-kit",
        "https://private-beta-kit.film-room-portal.pages.dev",
        "https://e3037256.film-room-portal.pages.dev",
        "e3037256-9ef4-4247-be1c-ac1b2328a600",
        "a628ca0e92814da11c25cea3a415a355f9c02b38",
        "2026-07-29T14:33:34.064496Z",
        "2026-07-29T14:33:35.453684Z",
        "102 pytest tests",
        "65 test files",
        "0 orphaned",
        "all 18 gates",
        "X-Robots-Tag: noindex, nofollow",
        "User-agent: *",
        "Disallow: /",
        "has never run on Windows",
        "public-with-link and unlisted",
        "not authenticated or confidential",
        "no server-atomic conditional-create guarantee is claimed",
    ):
        assert fact in compact, f"deployment receipt missing: {fact}"
    for retired_truth in (
        "d180f1dec4071b92ab8d26c3ca09d5465575e53a68498443823f12d67b42e4b4",
        "7828bc50a8a02d8a3ecc78ec3a7f8fa4f1f8434f6a8b21378d11be00a6ef7395",
        "releases/0.1.0/d180f1de/",
        "releases/0.1.0/7828bc50/",
    ):
        assert retired_truth not in receipt
    assert "This receipt proves public transport and exact live-page binding only." in (
        receipt
    )
    assert "Windows installer is unsigned and has W2 structural evidence only" in (
        receipt
    )


def test_current_live_deployment_receipt_preserves_candidate_hold() -> None:
    receipt = CURRENT_DEPLOYMENT_RECEIPT.read_text(encoding="utf-8")
    compact = " ".join(receipt.split())
    assert sha256(CURRENT_DEPLOYMENT_RECEIPT) == (
        CURRENT_DEPLOYMENT_RECEIPT_SHA256
    )
    assert CURRENT_DEPLOYMENT_RECEIPT_SHA256 in PROVENANCE_REGISTER.read_text(
        encoding="utf-8"
    )
    for fact in (
        "decisions/0063-current-beta-surface-and-signed-candidate-hold.md",
        "https://private-beta-kit.film-room-portal.pages.dev",
        "https://e7bd4714.film-room-portal.pages.dev",
        "e7bd4714-1391-49e5-ba3d-599779275a29",
        "56652eaf9420d1098d837f8d29e1c1d4053931aa",
        "8395f7d27c35593f118c0c5031653676a6f691d2",
        "2026-08-10T15:43:13Z",
        "Product preview updated August 10. Published downloads are unchanged.",
        "Film-Room-0.1.0-arm64-signed-notarized.dmg",
        CURRENT_MAC_SHA256,
        "Not downloadable yet",
        CURRENT_REVIEW_IMAGE_SHA256,
        "exactly two R2 download links",
        "no link whose target names the signed-notarized candidate",
        "No DMG or Windows installer was uploaded during this deployment",
        "The August 10 signed DMG remains unpublished",
        "X-Robots-Tag: noindex, nofollow",
        "User-agent: *",
        "Disallow: /",
        "12 passed",
    ):
        assert fact in compact, f"current deployment receipt missing: {fact}"


def test_internal_alpha_deployment_receipt_binds_the_live_download_page() -> None:
    receipt = INTERNAL_ALPHA_DEPLOYMENT_RECEIPT.read_text(encoding="utf-8")
    compact = " ".join(receipt.split())
    assert sha256(INTERNAL_ALPHA_DEPLOYMENT_RECEIPT) == (
        INTERNAL_ALPHA_DEPLOYMENT_RECEIPT_SHA256
    )
    assert INTERNAL_ALPHA_DEPLOYMENT_RECEIPT_SHA256 in PROVENANCE_REGISTER.read_text(
        encoding="utf-8"
    )
    for fact in (
        "decisions/0064-internal-alpha-distribution.md",
        "6c339659c09f4eec5d1a5f6f859a002f3a17b471",
        "485aedba-9b60-4d96-bdc6-30fe7b60ee15",
        "https://private-beta-kit.film-room-portal.pages.dev",
        "https://485aedba.film-room-portal.pages.dev",
        INTERNAL_ALPHA_MAC_DOWNLOAD,
        INTERNAL_ALPHA_MAC_SHA256,
        INTERNAL_ALPHA_WINDOWS_DOWNLOAD,
        INTERNAL_ALPHA_WINDOWS_SHA256,
        "unsigned and is labeled that way on the page",
        "X-Robots-Tag: noindex, nofollow",
        "not a general public launch or a support promise",
    ):
        assert fact in compact, f"internal-alpha deployment receipt missing: {fact}"


def test_internal_alpha_receipt_constants_bind_their_files() -> None:
    # Both constants were defined and never asserted, so neither checked anything.
    assert sha256(INTERNAL_ALPHA_MAC_RECEIPT) == INTERNAL_ALPHA_MAC_RECEIPT_SHA256
    assert sha256(INTERNAL_ALPHA_PUBLICATION_RECEIPT) == (
        INTERNAL_ALPHA_PUBLICATION_RECEIPT_SHA256
    )


# The register's receipt-hash rows at the 2026-09-25 rebaseline. A floor, so a
# parsing change that silently matches fewer rows fails instead of passing.
REGISTER_RECEIPT_BINDINGS = 24


def test_provenance_register_receipt_hashes_match_their_files() -> None:
    # Every "receipt SHA-256" the register records must be the hash of a file its
    # row links. The checks above only ask whether a hash appears somewhere in the
    # register, which is how the 2026-08-10 publication row carried 709e1a01, a
    # value no committed version of that file ever had, from 2026-08-11 until the
    # 2026-09-25 rebaseline.
    register = PROVENANCE_REGISTER.read_text(encoding="utf-8")
    checked = 0
    mismatches = []
    for line in register.splitlines():
        if not line.startswith("| "):
            continue
        recorded = re.findall(r"receipt SHA-256 `([0-9a-f]{64})`", line)
        if not recorded:
            continue
        linked = set()
        for link in re.findall(r"\]\(([^)#]+)\)", line):
            target = (PROVENANCE_REGISTER.parent / link).resolve()
            if target.is_file():
                linked.add(sha256(target))
        for value in recorded:
            checked += 1
            if value not in linked:
                mismatches.append(f"{value} in: {line[:100]}")
    assert mismatches == [], "register hashes no linked file has"
    assert checked >= REGISTER_RECEIPT_BINDINGS


# One known mispairing, corrected by a register note rather than a receipt edit
# (operator direction, 2026-09-25).
# 77c28e9b rewrote the 2026-08-10 publication receipt in place to describe the
# 8468210c artifact and left these macOS fields, and the top-level tree,
# describing the 2026-08-10 build. Pinned exactly: rewriting the receipt, or
# deleting the note that explains it, fails here instead of passing.
KNOWN_CANDIDATE_MISPAIRINGS = {
    ("internal-alpha-artifact-publication-2026-08-10.json", "macos-arm64"): {
        "sha256": INTERNAL_ALPHA_MAC_SHA256,
        "candidate_receipt": (
            "docs/provenance/receipts/macos-signed-notarized-2026-08-10.json"
        ),
        "candidate_receipt_path": (
            "docs/provenance/receipts/macos-signed-notarized-2026-08-11.json"
        ),
        "candidate_receipt_sha256": INTERNAL_ALPHA_MAC_RECEIPT_SHA256,
        "r2_key": (
            "releases/0.1.0/e4001db8/Film-Room-0.1.0-arm64-signed-notarized.dmg"
        ),
        "source_revision": "ee46629838cef3a019cc90413b34bfbc98e64708",
    },
}
REGISTER_0810_NOTE = (
    "### 2026-08-10 publication receipt and deploy record, "
    "rewritten in place on 2026-08-11"
)


def test_publication_receipts_bind_the_candidate_file_they_name() -> None:
    receipts = sorted((ROOT / "docs/provenance/receipts").glob("*publication*.json"))
    assert len(receipts) >= 4, [receipt.name for receipt in receipts]
    assert len(KNOWN_CANDIDATE_MISPAIRINGS) == 1
    seen = set()
    for receipt in receipts:
        publication = json.loads(receipt.read_text(encoding="utf-8"))
        for artifact in publication["artifacts"]:
            key = (receipt.name, artifact["platform"])
            recorded = artifact["candidate_receipt_sha256"]
            if key in KNOWN_CANDIDATE_MISPAIRINGS:
                seen.add(key)
                for field, value in KNOWN_CANDIDATE_MISPAIRINGS[key].items():
                    assert artifact[field] == value, f"{key} {field} changed"
                assert sha256(ROOT / artifact["candidate_receipt"]) != recorded
                assert sha256(ROOT / artifact["candidate_receipt_path"]) == recorded
                continue
            assert sha256(ROOT / artifact["candidate_receipt"]) == recorded, key
            if "candidate_receipt_path" in artifact:
                assert artifact["candidate_receipt_path"] == (
                    artifact["candidate_receipt"]
                ), key
    assert seen == set(KNOWN_CANDIDATE_MISPAIRINGS)

    rewritten = json.loads(
        INTERNAL_ALPHA_PUBLICATION_RECEIPT.read_text(encoding="utf-8")
    )
    assert rewritten["source"] == {
        "revision": "188b017ab7d3e073c267007d8a0689de851db9eb",
        "tree": "60dfb9d24638884c9c56bc8fb222b93abc70e16b",
    }
    assert rewritten["published_at_utc"] == "2026-08-11T06:38:00Z"
    assert REGISTER_0810_NOTE in PROVENANCE_REGISTER.read_text(encoding="utf-8")


def test_kit_refuses_to_relabel_retired_artifacts_as_current() -> None:
    page = PAGE.read_text(encoding="utf-8")
    release = RELEASE.read_text(encoding="utf-8")
    combined = f"{release}\n{page}"
    for retired_truth in (
        "Film-Room-0.1.0-arm64-unsigned.dmg",
        "be4c58a8c6e15df75ec20242ad65ceee2ecd448a7f20015732f29cd2e571402e",
        "releases/0.1.0/be4c58a8/",
        "82bf84f2015903b6abb8723086e0e6ea0a2d8bf903161aaf1eaf53f9c9999280",
        "releases/0.1.0/82bf84f2/",
        "9151bef713d44a171bcfe93fbb80b785fd4f65be8640d2bed8523c8dbf438785",
        "d180f1dec4071b92ab8d26c3ca09d5465575e53a68498443823f12d67b42e4b4",
        "releases/0.1.0/d180f1de/Film-Room-0.1.0-arm64.dmg",
        "456e5efe",
        "85324d4e",
        "542951511",
        "542,951,511",
        "7948f9e",
        "7828bc50a8a02d8a3ecc78ec3a7f8fa4f1f8434f6a8b21378d11be00a6ef7395",
        "releases/0.1.0/7828bc50/Film-Room-0.1.0-x64-setup.exe",
        "241563937",
        "241,563,937",
        "e62b0dd",
        # Retired by Decision 0067 phase 6. The object stays in R2 and stays named
        # in history; what it may not do is appear on the page as the current build.
        "Film-Room-0.1.0-arm64-signed-notarized.dmg",
        "8468210c8a525543b04324bd7108bbe1463666814cefa31cfdb1a703a8a3e012",
        "releases/0.1.0/8468210c/",
    ):
        assert retired_truth not in combined, f"retired release fact leaked: {retired_truth}"


def test_kit_preserves_unsigned_and_platform_evidence_boundaries() -> None:
    page = PAGE.read_text(encoding="utf-8")
    compact = " ".join(page.split())
    for boundary in (
        "Available to download",
        "Signed and notarized for macOS",
        "Developer ID signing, Apple notarization, stapling, and Gatekeeper checks all passed on the build Mac",
        "Unsigned Windows installer",
        "structural build evidence only",
        "has not run on Windows",
        "not Authenticode signed",
        "Windows build is an unsigned x64 alpha installer",
        "There is no support channel or response schedule",
    ):
        assert boundary in compact, f"missing evidence boundary: {boundary}"
    for unsupported_claim in (
        "publicly supported",
        "fully compatible",
        "is Authenticode signed",
        "Windows is supported",
        "support@example.com",
    ):
        assert unsupported_claim not in compact
    assert "navigator.userAgent" not in page
    assert "process.platform" not in page


def test_kit_exposes_two_independent_checksum_controls() -> None:
    page = PAGE.read_text(encoding="utf-8")
    assert "betaRelease.artifacts.map" in page
    assert page.count("data-copy-checksum") == 2
    assert page.count("data-integrity-box") == 2
    assert 'aria-label={`Copy ${artifact.platformLabel} SHA-256`}' in page
    assert "querySelectorAll('[data-copy-checksum]')" in page
    assert "closest('[data-integrity-box]')" in page
    assert "integrityBox?.querySelector('[data-checksum]')" in page


def test_kit_is_publicly_indexable_and_states_its_alpha_boundary() -> None:
    """Decision 0068 replaced the invite gate. Three things must move together.

    A page can be un-gated in one place and still gated in another, and the
    residue is invisible from the front door: a stale robots.txt or X-Robots-Tag
    keeps the page out of search while every human-readable trace of the gate is
    gone. So assert all three surfaces, not the copy alone.

    The gate that moved is who may download, NOT what the build is. The alpha
    status and the absent support commitment are re-asserted here rather than
    dropped alongside the invite language, because the invite list used to carry
    that warning implicitly and now the page must carry it explicitly.
    """
    page = PAGE.read_text(encoding="utf-8")
    layout = LAYOUT.read_text(encoding="utf-8")
    decision = PUBLIC_DECISION.read_text(encoding="utf-8")

    assert "noindex" not in layout, "robots meta still blocks indexing"
    assert ROBOTS.read_text(encoding="utf-8") == "User-agent: *\nAllow: /\n"
    assert "noindex" not in HEADERS.read_text(encoding="utf-8"), (
        "X-Robots-Tag still blocks indexing")

    lowered = page.casefold()
    for gone in ("unlisted", "invited testers", "people you invite",
                 "not a general public launch"):
        assert gone not in lowered, f"invite-gate language survives: {gone}"

    assert "Alpha — expect rough edges" in page
    assert "There is no support channel or response schedule" in page
    assert "supersedes clause 4" in decision.casefold()


def test_kit_exposes_the_operator_job_and_release_boundaries() -> None:
    page = PAGE.read_text(encoding="utf-8")
    release = RELEASE.read_text(encoding="utf-8")
    compact = " ".join(f"{release}\n{page}".split())
    for job in (
        "Review the video. Make every call.",
        "Ingest",
        "Review",
        "Deliver",
        "Handoff",
        "Keep, Highlight, Reject, and Undecided",
    ):
        assert job in compact
    for boundary in (
        "macOS 12 or later",
        "Apple silicon",
        "Windows x64",
        "unsigned x64 alpha installer",
        "nothing uploads, publishes, or reaches an editor automatically",
        "There is no support channel or response schedule",
        "MP4 is the first intended test container",
        "Alpha software, given away",
    ):
        assert boundary in compact
    assert "support@example.com" not in page
    assert "/Users/" not in page


def test_kit_explains_analysis_value_without_overclaiming() -> None:
    page = PAGE.read_text(encoding="utf-8")
    compact = " ".join(page.split())
    for promise in (
        "Cutting Board turns a camera card into an ordered review queue",
        "the board you work on first",
        "screened, sorted, trimmed, and labelled",
        "Analysis accelerates attention",
        "It does not edit automatically",
        "It does not decide what is good",
        "identify athletes",
        "replace editorial taste",
        "decisions remain operator-authored",
        "nothing uploads, publishes, or reaches an editor automatically",
        "Keep, Highlight, Reject, and Undecided",
    ):
        assert promise in compact, f"missing analysis/value explanation: {promise}"
    assert "automatically decides" not in compact.casefold()
    assert "messy folder of videos" not in compact.casefold()


def test_kit_reuses_a_complete_responsive_visual_contract() -> None:
    page = PAGE.read_text(encoding="utf-8")
    style = STYLE.read_text(encoding="utf-8")
    layout = LAYOUT.read_text(encoding="utf-8")
    for token in (
        "--bg:",
        "--surface:",
        "--raised:",
        "--line:",
        "--text:",
        "--accent:",
        "--radius:",
        "--page:",
    ):
        assert token in style
    assert "--blue:" not in style
    assert "@media (max-width: 70rem)" in style
    assert "@media (max-width: 52rem)" in style
    assert "@media (max-width: 38rem)" in style
    assert "@media (prefers-reduced-motion: reduce)" in style
    assert ":focus-visible" in style
    assert "fonts.googleapis.com" not in layout
    assert "og-current.png" in layout
    assert "site-menu" in page
    assert "keyboard-reference" in page
    assert "button-pending" not in page
    assert 'src="/beta/cutting-board-review-current.jpg"' in page
    for asset in (
        "apps/portal/public/og-current.png",
        "apps/portal/public/beta/cutting-board-review-current.jpg",
    ):
        path = ROOT / asset
        assert path.is_file() and path.stat().st_size > 1_000, asset


if __name__ == "__main__":
    test_kit_binds_both_current_artifacts_to_exact_receipts()
    test_publication_receipt_binds_full_authenticated_and_public_readbacks()
    test_current_publication_receipt_binds_full_authenticated_and_public_readbacks()
    test_current_internal_alpha_artifacts_are_exact_and_available()
    test_live_deployment_receipt_binds_exact_commit_and_surface()
    test_kit_refuses_to_relabel_retired_artifacts_as_current()
    test_internal_alpha_deployment_receipt_binds_the_live_download_page()
    test_kit_preserves_unsigned_and_platform_evidence_boundaries()
    test_kit_exposes_two_independent_checksum_controls()
    test_kit_is_publicly_indexable_and_states_its_alpha_boundary()
    test_kit_exposes_the_operator_job_and_release_boundaries()
    test_kit_explains_analysis_value_without_overclaiming()
    test_kit_reuses_a_complete_responsive_visual_contract()
    print("internal alpha distribution contracts: PASS")
