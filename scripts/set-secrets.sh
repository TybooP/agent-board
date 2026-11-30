#!/usr/bin/env bash
source "$(dirname "$0")/common.sh"

NOTIFIER="${NOTIFIER:-slack}"
secrets=(agent-board-github-token)
if [ "${ANTHROPIC_SECRET_PROJECT}" = "${PROJECT}" ]; then
  secrets+=("${ANTHROPIC_SECRET_NAME}")
else
  echo "Using the Anthropic key in ${ANTHROPIC_SECRET}"
fi
if [ "${NOTIFIER}" = "slack" ]; then
  secrets+=(agent-board-slack-bot-token agent-board-slack-signing-secret)
fi

for secret in "${secrets[@]}"; do
  if gcloud secrets describe "${secret}" --project "${PROJECT}" \
    >/dev/null 2>&1; then
    read -r -p "${secret} exists. Add a new version? [y/N] " answer
    [ "${answer}" = "y" ] || continue
  fi
  read -r -s -p "Value for ${secret}: " value
  echo
  if gcloud secrets describe "${secret}" --project "${PROJECT}" \
    >/dev/null 2>&1; then
    printf '%s' "${value}" | gcloud secrets versions add "${secret}" \
      --project "${PROJECT}" --data-file -
  else
    printf '%s' "${value}" | gcloud secrets create "${secret}" \
      --project "${PROJECT}" --data-file -
  fi
done

echo "Done. Next: make deploy PROJECT=${PROJECT} ALLOWED_DOMAIN=..."
