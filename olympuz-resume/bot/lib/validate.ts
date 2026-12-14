import { MISSING, type CandidateRecord } from "./types.js";

function clean(value: unknown): string {
  if (value === null || value === undefined) return MISSING;
  const text = String(value).trim();
  return text.length === 0 ? MISSING : text;
}

function isValidBirthdate(value: string): boolean {
  if (value === MISSING) return true;
  const match = value.match(/^(\d{2})\/(\d{2})\/(\d{4})$/);
  if (!match) return false;
  const month = Number(match[1]);
  const day = Number(match[2]);
  const year = Number(match[3]);
  if (month < 1 || month > 12 || day < 1 || day > 31) return false;
  const date = new Date(year, month - 1, day);
  return (
    date.getFullYear() === year &&
    date.getMonth() === month - 1 &&
    date.getDate() === day
  );
}

export type ValidationResult = {
  ok: boolean;
  candidate: CandidateRecord;
  issues: string[];
  incomplete: boolean;
};

export function normalizeCandidate(
  input: Partial<CandidateRecord> & Record<string, unknown>,
): ValidationResult {
  const candidate: CandidateRecord = {
    lastName: clean(input.lastName),
    firstName: clean(input.firstName),
    contactNumber: clean(input.contactNumber),
    address: clean(input.address),
    email: clean(input.email),
    bpoExperience: clean(input.bpoExperience),
    nonBpoExperience: clean(input.nonBpoExperience),
    highestEducation: clean(input.highestEducation),
    birthdate: clean(input.birthdate),
    sourceFilename: input.sourceFilename
      ? String(input.sourceFilename)
      : undefined,
    cnx: input.cnx ? String(input.cnx) : undefined,
    alorica: input.alorica ? String(input.alorica) : undefined,
  };

  const issues: string[] = [];
  if (!isValidBirthdate(candidate.birthdate)) {
    issues.push("Birthdate must be MM/DD/YYYY or N/A; never infer from age.");
    candidate.birthdate = MISSING;
  }

  const requiredIdentity = [
    candidate.lastName,
    candidate.firstName,
    candidate.email,
    candidate.contactNumber,
  ];
  const incomplete = requiredIdentity.every((v) => v === MISSING);

  if (incomplete) {
    issues.push("Missing core identity fields (name/email/phone).");
  }

  return {
    ok: issues.length === 0 && !incomplete,
    candidate,
    issues,
    incomplete,
  };
}

export function formatNineFields(candidate: CandidateRecord): string {
  return [
    `Last Name: ${candidate.lastName}`,
    `First Name: ${candidate.firstName}`,
    `Contact Number: ${candidate.contactNumber}`,
    `Address: ${candidate.address}`,
    `Email: ${candidate.email}`,
    `Summary Of BPO Experience (Months/Years): ${candidate.bpoExperience}`,
    `Summary Of None - BPO Experience (Months/Years): ${candidate.nonBpoExperience}`,
    `Highest Educational Attainment: ${candidate.highestEducation}`,
    `Birthdate: ${candidate.birthdate}`,
  ].join("\n");
}
