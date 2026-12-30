/* The guide can open one clip. Each change to the sample workspace is a user action. */
(() => {
  "use strict";
  const copy = {
    "en": {
      "title": "When does a corrected video become payable?",
      "steps": [
        [
          "Find the error",
          "Open DF-0001 from the annotation queue. The storyboard places the star on the left, but line 2 says “right”."
        ],
        [
          "Check the revision",
          "Choose Use sample revision, then Submit revision. Review the corrected line and approve all three lines."
        ],
        [
          "Check eligibility",
          "Send to client and accept the delivery. Only now can you reconcile the ¥12.50 video fee."
        ]
      ],
      "locate": "Open DF-0001"
    },
    "zh": {
      "title": "错译修好后，这条视频何时才能对账？",
      "steps": [
        [
          "定位错误",
          "从标注环节打开 DF-0001。分镜要求纸星放入左格，第二行却译成了放入右格。"
        ],
        [
          "复验修订稿",
          "点「填入示例修订稿」，再点「补交修订稿」。核对改动后选择「逐行核验通过」。"
        ],
        [
          "核对结算条件",
          "选择「提交客户验收」，再点「客户验收通过」。此时这条视频才可以按 ¥12.50 对账。"
        ]
      ],
      "locate": "打开 DF-0001"
    }
  };
  const toggle = document.createElement("button");
  toggle.id = "demo-toggle";
  toggle.type = "button";
  toggle.setAttribute("translate", "no");
  toggle.setAttribute("aria-controls", "demo-tour");
  document.querySelector("main > header .tools").prepend(toggle);

  const study = document.createElement("a");
  study.id = "study-link";
  study.setAttribute("translate", "no");
  document.querySelector("main > header .page-title .sub").append(study);

  const tour = document.createElement("section");
  tour.id = "demo-tour";
  tour.setAttribute("translate", "no");
  tour.hidden = new URLSearchParams(location.search).get("tour") !== "1";
  toggle.setAttribute("aria-expanded", String(!tour.hidden));
  toggle.addEventListener("click", () => {
    tour.hidden = !tour.hidden;
    toggle.setAttribute("aria-expanded", String(!tour.hidden));
  });
  const title = document.createElement("h2");
  const steps = document.createElement("ol");
  for (let i = 0; i < copy.en.steps.length; i++) {
    const item = document.createElement("li");
    item.append(document.createElement("strong"), document.createElement("span"));
    steps.append(item);
  }
  const locate = document.createElement("button");
  locate.type = "button";
  steps.firstElementChild.append(locate);
  locate.dataset.op = "case";
  locate.dataset.id = "DF-0001";
  let step = 0, expanded = false;
  const showAll = document.createElement("button");
  showAll.className = "show-guide";
  showAll.type = "button";
  showAll.onclick = () => { expanded = !expanded; translate(); };
  tour.append(title, steps, showAll);
  document.querySelector("main > header").after(tour);

  function translate() {
    const english = window.Lang?.en !== false;
    const content = english ? copy.en : copy.zh;
    study.href = "./docs/study.html?lang=" + (english ? "en" : "zh") + "#R16";
    study.textContent = english ? "Replay Qwen’s risk calls →" : "回放 Qwen 预警实测 →";
    toggle.textContent = english ? "60-second tour" : "60 秒上手";
    title.textContent = content.title;
    Array.from(steps.children).forEach((item, i) => {
      const [heading, instruction] = content.steps[i];
      item.children[0].textContent = heading;
      item.children[1].textContent = instruction;
      item.hidden = !expanded && step !== i;
      item.dataset.step = "0" + (i + 1);
    });
    showAll.textContent = expanded ? (english ? "Current step" : "只看当前步骤") : (english ? "Show all steps" : "查看全部步骤");
    showAll.setAttribute("aria-expanded", String(expanded));
    locate.textContent = content.locate + " →";
    steps.children[step].append(locate);
  }
  window.addEventListener("flow-clip", ({detail}) => {
    if (detail.id !== "DF-0001" || tour.hidden) return;
    step = ["ready","sent","accepted","paid"].includes(detail.status) ? 2 : 1;
    translate();
    const tip = document.createElement("p");
    tip.className = "notice guide-tip";
    tip.setAttribute("translate", "no");
    const english = window.Lang?.en !== false;
    const done = ["accepted","paid"].includes(detail.status);
    tip.textContent = done
      ? (english ? "Client accepted. Close this clip and open the projected shortfall to compare capacity." :
        "客户已验收。关闭此条，点最早交期风险，对比两种产能安排。")
      : (english ? copy.en : copy.zh).steps[step][1];
    document.querySelector("#drawer .content")?.prepend(tip);
  });
  window.addEventListener("langchange", translate);
  translate();
})();
