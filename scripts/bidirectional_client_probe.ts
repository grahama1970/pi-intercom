import { once } from "node:events";
import { spawn } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { IntercomClient } from "../broker/client.ts";
import { getTsxCliPath } from "../broker/spawn.ts";
import type { Message, SessionInfo } from "../types.ts";

const repoDir = path.resolve(import.meta.dirname, "..");
const homeDir = mkdtempSync(path.join(tmpdir(), "pi-intercom-eval-home-"));
process.env.HOME = homeDir;
process.env.USERPROFILE = homeDir;

function waitForBrokerReady(broker: ReturnType<typeof spawn>): Promise<void> {
  const stdout = broker.stdout;
  if (!stdout) throw new Error("Broker stdout is unavailable");
  return new Promise((resolve, reject) => {
    const timeout = setTimeout(() => done(new Error("Broker startup timed out")), 10_000);
    const onStdout = (chunk: Buffer) => {
      if (chunk.toString().includes("Intercom broker started")) done();
    };
    const onExit = (code: number | null, signal: NodeJS.Signals | null) => done(new Error(`Broker exited before startup (code=${code}, signal=${signal})`));
    const done = (error?: Error) => {
      clearTimeout(timeout);
      stdout.off("data", onStdout);
      broker.off("exit", onExit);
      error ? reject(error) : resolve();
    };
    stdout.on("data", onStdout);
    broker.once("exit", onExit);
  });
}

const broker = spawn(process.execPath, [getTsxCliPath(), path.join(repoDir, "broker", "broker.ts")], {
  cwd: repoDir,
  env: { ...process.env, HOME: homeDir, USERPROFILE: homeDir },
  stdio: ["ignore", "pipe", "pipe"],
});

const planner = new IntercomClient();
const worker = new IntercomClient();

try {
  await waitForBrokerReady(broker);
  const now = Date.now();
  await planner.connect({ name: "planner", cwd: repoDir, model: "test", pid: process.pid, startedAt: now, lastActivity: now });
  await worker.connect({ name: "worker", cwd: repoDir, model: "test", pid: process.pid, startedAt: now, lastActivity: now });

  const question = {
    schema: "lazy_report_shame.collab_question.v1",
    question_id: "pi-intercom-eval-bidirectional-json",
    triage: { code: "shame_unclassified_3735e91b", layer: "pi-intercom", cause: "bidirectional eval" },
    question: "Is the JSON exchange valid?",
    required_response_schema: "lazy_report_shame.collab_answer.v1",
    allowed_answers: ["SUFFICIENT", "NEEDS_FIX"],
  };
  const answer = {
    schema: "lazy_report_shame.collab_answer.v1",
    question_id: question.question_id,
    answer: "SUFFICIENT",
    allowed_answers: question.allowed_answers,
    triage: question.triage,
    proof_boundary: "broker-mediated ask/reply probe",
  };

  const receivedByWorker = once(worker, "message") as Promise<[SessionInfo, Message]>;
  const sentQuestion = await planner.send("worker", { text: JSON.stringify(question), expectsReply: true });
  const [fromPlanner, inboundQuestion] = await receivedByWorker;
  if (!sentQuestion.delivered || fromPlanner.id !== planner.sessionId || inboundQuestion.content.text !== JSON.stringify(question)) {
    throw new Error("question delivery failed");
  }

  const receivedByPlanner = once(planner, "message") as Promise<[SessionInfo, Message]>;
  const sentAnswer = await worker.send(fromPlanner.id, { text: JSON.stringify(answer), replyTo: inboundQuestion.id });
  const [fromWorker, inboundAnswer] = await receivedByPlanner;
  if (!sentAnswer.delivered || fromWorker.id !== worker.sessionId || inboundAnswer.replyTo !== inboundQuestion.id || inboundAnswer.content.text !== JSON.stringify(answer)) {
    throw new Error("answer delivery failed");
  }

  console.log(JSON.stringify({
    schema: "pi_intercom.bidirectional_client_probe.v1",
    status: "PASS",
    question_delivered: true,
    answer_delivered: true,
    reply_to_bound: true,
    question,
    answer,
  }, null, 2));
} finally {
  await planner.disconnect().catch(() => undefined);
  await worker.disconnect().catch(() => undefined);
  broker.kill("SIGTERM");
  await once(broker, "exit").catch(() => undefined);
  rmSync(homeDir, { recursive: true, force: true });
}
