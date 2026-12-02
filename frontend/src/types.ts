export type CategoryScore = {
  score: number;
  maximum: number;
  explanation: string;
};

export type EvidenceItem = {
  requirement: string;
  evidence: string;
  relevance?: string;
};

export type ReviewAnalysis = {
  inputValidation?: {
    isJobDescription: boolean;
    reason: string;
  };
  jobRole?: string;
  matchScore: number;
  matchLevel: string;
  summary: string;
  categoryScores: {
    requiredSkills: CategoryScore;
    relevantWorkExperience: CategoryScore;
    responsibilitiesAndSeniority: CategoryScore;
    projects: CategoryScore;
    educationAndCertifications: CategoryScore;
    preferredSkills: CategoryScore;
  };
  strengths: EvidenceItem[];
  gaps: EvidenceItem[];
  recommendations: string[];
};

export type SavedReview = {
  id: string;
  created_at: string;
  job_description: string;
  analysis: ReviewAnalysis;
  pdf_path?: string;
  pdfPreviewUrl?: string;
};
