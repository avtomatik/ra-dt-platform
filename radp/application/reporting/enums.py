from enum import StrEnum


class CertificateReportStatus(StrEnum):
    ALL = "ALL"
    VALID = "VALID"


class CertificateClassification(StrEnum):
    KEY_CARRIER = "Сертификат на ключевом носителе"
    CORPORATE = "Корпоративный сертификат"
