"""Unit tests for IOC extraction (no Telegram connection required)."""

import pytest
from tg_osint.scraper import _extract_iocs, _extract_urls


def test_extract_ip():
    iocs = _extract_iocs("Malicious IP: 185.220.101.42")
    assert any(i["ioc_type"] == "ip" and i["value"] == "185.220.101.42" for i in iocs)


def test_private_ip_excluded():
    iocs = _extract_iocs("Local: 192.168.1.1 and 10.0.0.1")
    assert not any(i["ioc_type"] == "ip" for i in iocs)


def test_extract_md5():
    iocs = _extract_iocs("Hash: d41d8cd98f00b204e9800998ecf8427e")
    assert any(i["ioc_type"] == "hash_md5" for i in iocs)


def test_extract_sha256():
    iocs = _extract_iocs("SHA256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855")
    assert any(i["ioc_type"] == "hash_sha256" for i in iocs)


def test_extract_email():
    iocs = _extract_iocs("Contact: admin@evil.com")
    assert any(i["ioc_type"] == "email" and i["value"] == "admin@evil.com" for i in iocs)


def test_extract_bitcoin():
    iocs = _extract_iocs("Pay to: 1A1zP1eP5QGefi2DMPTfTL5SLmv7Divf8a")
    assert any(i["ioc_type"] == "bitcoin" for i in iocs)


def test_extract_urls():
    urls = _extract_urls("Visit https://example.com/path?q=1 for more info")
    assert "https://example.com/path?q=1" in urls


def test_no_false_positives_in_clean_text():
    iocs = _extract_iocs("Hello world, this is a normal message with no IOCs!")
    assert iocs == []
