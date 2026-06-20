use std::fmt;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ErrorCode {
    ValidationFailed,
    ComplianceBlocked,
    DncBlocked,
    NotReviewed,
    DuplicateImport,
    SourceDisabled,
    JobNotFound,
    JobDead,
    DbError,
    InternalError,
}

impl ErrorCode {
    pub fn as_str(self) -> &'static str {
        match self {
            Self::ValidationFailed => "VALIDATION_FAILED",
            Self::ComplianceBlocked => "COMPLIANCE_BLOCKED",
            Self::DncBlocked => "DNC_BLOCKED",
            Self::NotReviewed => "NOT_REVIEWED",
            Self::DuplicateImport => "DUPLICATE_IMPORT",
            Self::SourceDisabled => "SOURCE_DISABLED",
            Self::JobNotFound => "JOB_NOT_FOUND",
            Self::JobDead => "JOB_DEAD",
            Self::DbError => "DB_ERROR",
            Self::InternalError => "INTERNAL_ERROR",
        }
    }
}

impl fmt::Display for ErrorCode {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.as_str())
    }
}
