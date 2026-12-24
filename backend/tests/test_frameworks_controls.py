import sys
import os

# Add backend directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_list_frameworks():
    resp = client.get("/api/frameworks")
    assert resp.status_code == 200
    frameworks = resp.json()
    codes = [fw["code"] for fw in frameworks]
    assert "NIST_CSF_2_0" in codes, "NIST CSF 2.0 framework missing"
    assert "DPDP_ACT_2023" in codes, "DPDP Act 2023 framework missing"
    print(f"PASS: /api/frameworks returned {len(frameworks)} frameworks: {codes}")
    return frameworks


def test_framework_detail(framework_id: int):
    resp = client.get(f"/api/frameworks/{framework_id}")
    assert resp.status_code == 200
    fw = resp.json()
    assert "controls" in fw
    assert len(fw["controls"]) > 0
    print(f"PASS: /api/frameworks/{framework_id} detail returned {len(fw['controls'])} controls for '{fw['name']}'.")


def test_nist_csf_controls():
    resp = client.get("/api/controls?framework_code=NIST_CSF_2_0")
    assert resp.status_code == 200
    controls = resp.json()
    categories = set(c["category"] for c in controls)
    
    # NIST CSF 2.0 covers all 6 Core Functions
    expected_functions = {"GOVERN", "IDENTIFY", "PROTECT", "DETECT", "RESPOND", "RECOVER"}
    assert expected_functions.issubset(categories), f"Missing core functions. Found: {categories}"
    print(f"PASS: NIST CSF 2.0 has {len(controls)} controls covering all 6 Core Functions: {sorted(list(categories))}")


def test_dpdp_controls():
    resp = client.get("/api/controls?framework_code=DPDP_ACT_2023")
    assert resp.status_code == 200
    controls = resp.json()
    control_ids = [c["control_id"] for c in controls]
    
    # Check official statutory requirements
    assert "DPDP-SEC-5" in control_ids  # Notice
    assert "DPDP-SEC-6" in control_ids  # Consent & Withdrawal
    assert "DPDP-SEC-8.6" in control_ids  # Breach Notification
    assert "DPDP-SEC-8.7" in control_ids  # Data Erasure
    assert "DPDP-SEC-10" in control_ids  # DPO & SDF
    assert "DPDP-SEC-12" in control_ids  # Rights
    print(f"PASS: DPDP 2023 has {len(controls)} statutory controls: {control_ids}")


def test_control_detail_and_requirements():
    resp = client.get("/api/controls?framework_code=DPDP_ACT_2023")
    assert resp.status_code == 200
    controls = resp.json()
    target_ctrl = next(c for c in controls if c["control_id"] == "DPDP-SEC-6")
    
    detail_resp = client.get(f"/api/controls/{target_ctrl['id']}")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert len(detail["requirements"]) >= 2
    req_codes = [r["req_code"] for r in detail["requirements"]]
    print(f"PASS: Control {detail['control_id']} detail has {len(detail['requirements'])} requirements: {req_codes}")


def test_create_custom_framework_and_control():
    import uuid
    unique_code = f"ISO_27001_{uuid.uuid4().hex[:6].upper()}"
    # 1. Create ISO 27001 framework
    fw_resp = client.post(
        "/api/frameworks",
        json={
            "code": unique_code,
            "name": f"ISO/IEC 27001 Extension ({unique_code})",
            "version": "2022",
            "description": "International standard for Information Security Management Systems (ISMS).",
            "category": "International Information Security Standards",
        }
    )
    assert fw_resp.status_code == 201, f"Framework creation failed: {fw_resp.text}"
    fw_data = fw_resp.json()
    fw_id = fw_data["id"]
    print(f"PASS: Created custom framework '{fw_data['name']}' (ID: {fw_id}).")

    # 2. Add control A.5.15 (Access Control)
    ctrl_resp = client.post(
        "/api/controls",
        json={
            "framework_id": fw_id,
            "control_id": "ISO-A.5.15",
            "title": "Access Control",
            "category": "ORGANIZATIONAL_CONTROLS",
            "description": "Rules for access control based on business and information security requirements shall be defined and applied.",
            "guidance": "Implement formal user registration, access provisioning, and privilege management procedures.",
            "requirements": [
                {"req_code": "ISO-A.5.15.1", "text": "Formal access control policy must be established.", "mandatory": True},
            ],
        }
    )
    assert ctrl_resp.status_code == 201
    ctrl_data = ctrl_resp.json()
    assert ctrl_data["requirements_count"] == 1
    print(f"PASS: Added control '{ctrl_data['control_id']}' to framework #{fw_id}.")

    # 3. Add requirement to the control
    req_resp = client.post(
        "/api/requirements",
        json={
            "control_id": ctrl_data["id"],
            "req_code": "ISO-A.5.15.2",
            "text": "Access rights must be revoked upon termination of employment.",
            "mandatory": True,
        }
    )
    assert req_resp.status_code == 201
    print(f"PASS: Added requirement {req_resp.json()['req_code']} to control #{ctrl_data['id']}.")


if __name__ == "__main__":
    print("--- RUNNING VERIDEXA FRAMEWORKS & CONTROLS TEST SUITE ---")
    frameworks = test_list_frameworks()
    test_framework_detail(frameworks[0]["id"])
    test_nist_csf_controls()
    test_dpdp_controls()
    test_control_detail_and_requirements()
    test_create_custom_framework_and_control()
    print("ALL FRAMEWORKS & CONTROLS TESTS PASSED SUCCESSFULLY!")
