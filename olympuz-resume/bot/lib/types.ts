export type CandidateRecord = {
  lastName: string;
  firstName: string;
  contactNumber: string;
  address: string;
  email: string;
  bpoExperience: string;
  nonBpoExperience: string;
  highestEducation: string;
  birthdate: string;
  sourceFilename?: string;
  cnx?: string;
  alorica?: string;
};

export type EmploymentPeriod = {
  company: string;
  role?: string;
  start: string;
  end: string | "Present" | "Current";
  category: "bpo" | "non_bpo";
};

export type BatchReport = {
  totalResumesReceived: number;
  successfullyProcessed: number;
  incompleteResumes: number;
  failedExtractions: number;
  potentialDuplicateCandidates: number;
  alreadyInShortlistSkipped: number;
  successfullyMovedToShortlist: number;
  unableToMoveToShortlist: number;
  recordsReadyForReview: number;
  recordsUploaded: number;
  failedFilenames: string[];
  incompleteFilenames: string[];
  duplicateFilenames: string[];
};

export const MISSING = "N/A";

export const SHEET_TAB = "JS Sheet";
export const SPREADSHEET_ID_DEFAULT =
  "12B9N-5AGpWBT8R1ePXBZIwnFmBC7MadIPo5NESUbAuw";

export const FIELD_ORDER = [
  "Last Name",
  "First Name",
  "Contact Number",
  "Address",
  "Email",
  "Summary Of BPO Experience (Months/Years)",
  "Summary Of None - BPO Experience (Months/Years)",
  "Highest Educational Attainment",
  "Birthdate",
] as const;
