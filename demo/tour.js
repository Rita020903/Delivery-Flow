/* The guide only moves focus. Each change to the sample workspace is a user action. */
(() => {
  "use strict";
  const copy = {
    "en": {
      "title": "When does a corrected video become payable?",
      "steps": [
        [
          "Find the error",
          "Open Guide and choose DF-0001. Line 2 puts the paper star on the right. The scene calls for the left."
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
      "locate": "Locate Guide"
    },
    "zh": {
      "title": "错译修好后，这条视频何时才能对账？",
      "steps": [
        [
          "定位错误",
          "打开「指标说明」，选择 DF-0001。第二行把纸星译成了放入右格，分镜要求放入左格。"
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
      "locate": "定位指标说明"
    }
  };
  const tour = document.createElement("details");
  tour.id = "demo-tour";
  tour.setAttribute("translate", "no");
  tour.open = new URLSearchParams(location.search).get("tour") === "1";

  const summary = document.createElement("summary");
  const label = document.createElement("span");
  const title = document.createElement("span");
  summary.append(label, title);
  const steps = document.createElement("ol");
  for (let i = 0; i < copy.en.steps.length; i++) {
    const item = document.createElement("li");
    item.append(document.createElement("strong"), document.createElement("span"));
    steps.append(item);
  }
  const locate = document.createElement("button");
  locate.type = "button";
  steps.firstElementChild.append(locate);
  tour.append(summary, steps);
  document.querySelector("main").prepend(tour);

  function translate() {
    const english = window.Lang?.en !== false;
    const content = english ? copy.en : copy.zh;
    label.textContent = english ? "60-second tour" : "60 秒上手";
    title.textContent = content.title;
    Array.from(steps.children).forEach((item, i) => {
      const [heading, instruction] = content.steps[i];
      item.children[0].textContent = heading;
      item.children[1].textContent = instruction;
    });
    locate.textContent = content.locate + " ↓";
  }
  window.addEventListener("langchange", translate);
  translate();

  locate.addEventListener("click", () => {
    const target = document.querySelector("#guide");
    if (!target) return;
    target.classList.add("demo-spotlight");
    target.addEventListener("blur", () => target.classList.remove("demo-spotlight"), { once: true });
    target.focus({ preventScroll: true });
    target.scrollIntoView({ block: "center", inline: "nearest" });
  });
})();
