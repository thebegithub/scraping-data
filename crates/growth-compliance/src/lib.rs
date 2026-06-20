#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ExportGateInput {
    pub review_status: Option<String>,
    pub creator_dnc: bool,
    pub contact_dnc: bool,
    pub has_contact_basis: bool,
    pub campaign_target_status: Option<String>,
}

pub fn can_export(input: &ExportGateInput) -> Result<(), &'static str> {
    if input.creator_dnc || input.contact_dnc {
        return Err("DNC_BLOCKED");
    }

    if input.review_status.as_deref() != Some("approved_for_campaign") {
        return Err("NOT_REVIEWED");
    }

    if !input.has_contact_basis {
        return Err("COMPLIANCE_BLOCKED");
    }

    if input.campaign_target_status.as_deref() != Some("approved") {
        return Err("COMPLIANCE_BLOCKED");
    }

    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn blocks_without_human_approval() {
        let input = ExportGateInput {
            review_status: Some("relevant".into()),
            creator_dnc: false,
            contact_dnc: false,
            has_contact_basis: true,
            campaign_target_status: Some("approved".into()),
        };

        assert_eq!(can_export(&input), Err("NOT_REVIEWED"));
    }

    #[test]
    fn allows_approved_non_dnc_target_with_contact_basis() {
        let input = ExportGateInput {
            review_status: Some("approved_for_campaign".into()),
            creator_dnc: false,
            contact_dnc: false,
            has_contact_basis: true,
            campaign_target_status: Some("approved".into()),
        };

        assert_eq!(can_export(&input), Ok(()));
    }
}
