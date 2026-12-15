#!/usr/bin/env python3
"""
Generate a DoveRunner (PallyCon) license token for Widevine playback.

The token is used as the value of the 'pallycon-customdata-v2' HTTP header
when requesting a DRM license from DoveRunner's license server at:
  https://drm-license.doverunner.com/ri/licenseManager.do

Prerequisites:
  pip install python-pallycon

Usage:
  python doverunner_license_token.py \
    --site-id YOUR_SITE_ID \
    --site-key YOUR_SITE_KEY \
    --access-key YOUR_ACCESS_KEY \
    --content-id test-content-01

Optional:
  --drm-type    DRM type: Widevine (default), PlayReady, FairPlay
  --user-id     Viewer identifier (default: test-user)
  --duration    License duration in seconds (default: 3600)
"""

import argparse

from pallycon import PallyConClient


DRM_TYPES = {
    "Widevine": PallyConClient.DrmType.WIDEVINE.value,
    "PlayReady": PallyConClient.DrmType.PLAYREADY.value,
    "FairPlay": PallyConClient.DrmType.FAIRPLAY.value,
}


def main():
    parser = argparse.ArgumentParser(
        description="Generate a DoveRunner (PallyCon) license token"
    )
    parser.add_argument("--site-id", required=True, help="DoveRunner Site ID")
    parser.add_argument("--site-key", required=True, help="DoveRunner Site Key (32 chars)")
    parser.add_argument("--access-key", required=True, help="DoveRunner Access Key")
    parser.add_argument("--content-id", required=True, help="Content ID (must match CPIX request)")
    parser.add_argument("--drm-type", default="Widevine", choices=DRM_TYPES.keys(), help="DRM type (default: Widevine)")
    parser.add_argument("--user-id", default="test-user", help="Viewer identifier (default: test-user)")
    parser.add_argument("--duration", type=int, default=3600, help="License duration in seconds (default: 3600)")
    args = parser.parse_args()

    client = PallyConClient(
        site_id=args.site_id,
        site_key=args.site_key,
        access_key=args.access_key,
        drm_type=DRM_TYPES[args.drm_type],
        user_id=args.user_id,
        content_id=args.content_id,
        license_rule={
            "policy_version": 2,
            "playback_policy": {
                "persistent": False,
                "license_duration": args.duration,
            },
        },
    )

    print(client.license_token)


if __name__ == "__main__":
    main()
