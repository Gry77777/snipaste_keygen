"""[L1] 复用仓库算法构造并自校验本机授权载荷。"""

from __future__ import annotations

import base64
import json
from datetime import datetime

from keygen.device_id import (
    calculate_adjacent_char_diff_sum,
    gen_expected_machineid,
    get_machine_guid,
    get_workgroup,
)
from keygen.main import (
    Ed25519Helper,
    PRIVATE_KEY,
    PUBLIC_KEY,
    gzip_compress,
    gzip_decompress,
    s_xor,
)

from .L0_models import LicenseArtifact


class LicenseError(RuntimeError):
    pass


class LicenseBuilder:
    def for_host(self, name: str) -> LicenseArtifact:
        workgroup = get_workgroup()
        machine_guid = get_machine_guid()
        if not workgroup:
            raise LicenseError("读取 Windows 工作组失败")
        if not machine_guid:
            raise LicenseError("读取 MachineGuid 失败")
        machine_id = gen_expected_machineid(machine_guid, 9)
        return self.build(name=name, workgroup=workgroup, machine_id=machine_id)

    def build(self, name: str, workgroup: str, machine_id: str) -> LicenseArtifact:
        clean_name = name.strip()
        if not clean_name:
            raise LicenseError("授权名称不能为空")

        now = datetime.now().replace(microsecond=0)
        payload = {
            "nam": clean_name,
            "eml": "LOCAL_USER@LOCAL_FIXTURE.invalid",
            "lic": "LOCAL",
            "dev": 666,
            "pln": "Personal",
            "dom": workgroup,
            "api": 0,
            "iat": now.isoformat(sep=" "),
            "exp": "2099-01-01 00:00:00",
            "exx": "2099-01-01 00:00:00",
            "ref": "2099-01-01 00:00:00",
            "hwi": {
                "machineid": machine_id,
                "platform": 1,
                "domain": "",
            },
        }
        message = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        signature = Ed25519Helper.sign_message(PRIVATE_KEY, message)
        if not Ed25519Helper.verify_signature(PUBLIC_KEY, message, signature):
            raise LicenseError("生成端 Ed25519 自校验失败")

        body = s_xor(signature, gzip_compress(message))
        encoded = base64.standard_b64encode(signature + body).decode("ascii")
        check_char = calculate_adjacent_char_diff_sum(encoded)
        code = f"0{check_char}-{encoded}"
        artifact = LicenseArtifact(code, clean_name, workgroup, machine_id, payload)
        self.verify(artifact)
        return artifact

    def verify(self, artifact: LicenseArtifact) -> dict[str, object]:
        code = artifact.code
        if len(code) <= 3 or code[0] != "0" or code[2] != "-":
            raise LicenseError("授权码外层格式自校验失败")
        encoded = code[3:]
        if code[1] != calculate_adjacent_char_diff_sum(encoded):
            raise LicenseError("授权码校验字符自校验失败")
        raw = base64.b64decode(encoded, validate=True)
        if len(raw) < 65:
            raise LicenseError("授权载荷长度不足")
        signature, body = raw[:64], raw[64:]
        message = gzip_decompress(s_xor(signature, body))
        if not Ed25519Helper.verify_signature(PUBLIC_KEY, message, signature):
            raise LicenseError("授权载荷签名自校验失败")
        parsed = json.loads(message.decode("utf-8"))
        if parsed != artifact.payload:
            raise LicenseError("授权载荷 JSON 自校验失败")
        return parsed
