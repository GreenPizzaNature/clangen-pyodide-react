import { test, expect } from "@playwright/test";

test("signup and gameplay", async ({ page }) => {
  test.setTimeout(1200000);
  await page.goto("http://localhost:5173");

  // Redirect to signup page when no account
  // Also confirms that clangen loaded successfully
  await expect(page).toHaveURL(/signup/, { timeout: 30 * 1000 });
  await expect(page).toHaveTitle("Welcome! | ClanGen Simulator");

  // entered create new clan page
  await page.getByRole("link", { name: "Create New Clan" }).click();
  await expect(page).toHaveTitle("New Clan | ClanGen Simulator");

  // sign up
  await page.locator("#clan-name-input").fill("Test");

  // select cats
  const leader = page.locator("[name='leader']");
  const deputy = page.locator("[name='deputy']");
  const med = page.locator("[name='med']");

  await leader.selectOption({ index: 1 });
  await deputy.selectOption({ index: 1 });
  await med.selectOption({ index: 1 });

  const leaderName: string = await leader.evaluate(
    "el => el.options[el.selectedIndex].text",
  );
  const deputyName: string = await deputy.evaluate(
    "el => el.options[el.selectedIndex].text",
  );
  const medName: string = await med.evaluate(
    "el => el.options[el.selectedIndex].text",
  );

  // submit
  await page.getByRole("button", { name: "Submit" }).click();

  const profileInfo = page.locator(".profile-info").first();
  await profileInfo.waitFor();

  // loaded ok?
  await expect(profileInfo).toHaveText(/TestClan/);
  await expect(profileInfo).toHaveText(/Newleaf/);
  await expect(profileInfo).toHaveText(/0 moons/);

  // correct page?
  await expect(page).toHaveURL("http://localhost:5173/cats");

  // selected cats ok?
  const catsList = page.locator(".cats-list").first();
  await expect(catsList).toHaveText(RegExp(deputyName));
  await expect(catsList).toHaveText(RegExp(medName));

  // check that it saved
  await page.reload();
  await expect(profileInfo).toHaveText(/TestClan/);
  await expect(profileInfo).toHaveText(/Newleaf/);
  await expect(profileInfo).toHaveText(/0 moons/);

  // Exercise custom simulation and persisted state in an isolated test Clan.
  const errors: string[] = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("dialog", async dialog => { errors.push(dialog.message()); await dialog.dismiss(); });
  await page.getByRole("link", {name:/Next Moon/}).click();
  for (let moon = 1; moon <= 3; moon++) {
    await page.getByRole("button", { name: "Timeskip One Moon" }).click();
    await expect(page.getByText(`${moon} moons`, { exact: true }).first()).toBeVisible({ timeout: 90000 });
    await expect(page.getByRole("button", { name: "Timeskip One Moon" })).toBeEnabled({ timeout: 90000 });
  }
  for (const [route, heading, loaded] of [
    ["nursery", "Nursery", /Litters \(/],
    ["medicine", "Medicine", /cats with recorded conditions/],
    ["history", "Clan history", /Recorded from moon/],
    ["statistics", "Population statistics", /Living Clan cats/],
  ] as const) {
    await page.getByRole("button", {name: "More",exact:true}).click();
    await page.getByRole("link", {name:heading,exact:true}).click();
    await expect(page.getByRole("heading", { name: heading, exact: true })).toBeVisible({ timeout: 90000 });
    await expect(page.getByText(loaded).first()).toBeVisible({ timeout: 90000 });
    await expect(page.getByText("Unable to load Clan information.")).toHaveCount(0);
  }
  await page.getByRole("button", {name:"More",exact:true}).click();
  await page.getByRole("link", {name:"Cats",exact:true}).click();
  await expect(page.locator(".profile-info").first()).toHaveText(/3 moons/, { timeout: 90000 });
  await page.getByRole("link", {name:"Mediate",exact:true}).click();
  await expect(page.getByText(/Family counseling \(/)).toBeVisible({timeout:90000});
  await expect(page.getByText(/Emotional care \(/)).toBeVisible();
  const workload=page.locator("summary").filter({hasText:/Mediator workload/});
  await expect(workload).toBeVisible({timeout:90000});
  if ((await workload.locator("..").getAttribute("open")) === null) await workload.click();
  const autoCare=page.getByRole("checkbox",{name:/Automatically handle requested therapy/});
  await expect(autoCare).not.toBeChecked();
  await autoCare.click();
  await expect(autoCare).toBeChecked();
  await expect(autoCare).toBeEnabled();
  await page.reload();
  await expect(workload).toBeVisible({timeout:90000});
  if ((await workload.locator("..").getAttribute("open")) === null) await workload.click();
  await expect(autoCare).toBeChecked({timeout:90000});
  await autoCare.click();
  await expect(autoCare).not.toBeChecked();
  await expect(autoCare).toBeEnabled();
  await page.getByRole("link",{name:"Training",exact:true}).click();
  await expect(page).toHaveURL(/\/training$/);
  await expect(page.getByRole("heading",{name:/Apprentice training/i}).first()).toBeVisible({timeout:90000});
  await page.getByRole("link",{name:"Patrols",exact:true}).click();
  await expect(page).toHaveURL(/\/patrols$/);
  await expect(page.getByRole("heading",{name:/Territory & Patrols/i}).first()).toBeVisible({timeout:90000});
  // Exercise narrow iPhone-sized navigation without touching a real save.
  await page.setViewportSize({width:390,height:844});
  await page.getByRole("button",{name:"More",exact:true}).click();
  await page.getByRole("button",{name:/Find any cat/}).click();
  await expect(page.getByRole("textbox",{name:"Search cats"})).toBeVisible();
  await page.getByRole("textbox",{name:"Search cats"}).fill("zzzz-no-such-cat");
  await expect(page.getByText("0 matching cats",{exact:true})).toBeVisible({timeout:90000});
  await page.getByRole("button",{name:"Close ×",exact:true}).click();
  await page.getByRole("link",{name:/Next Moon/}).click();
  for(let moon=4;moon<=100;moon++){
    await page.getByRole("button",{name:"Timeskip One Moon"}).click();
    await expect(page.getByText(`${moon} moons`,{exact:true}).first()).toBeVisible({timeout:90000});
    await expect(page.getByRole("button",{name:"Timeskip One Moon"})).toBeEnabled({timeout:90000});
    if(moon%20===0){
      await page.reload();
      await expect(page.getByText(`${moon} moons`,{exact:true}).first()).toBeVisible({timeout:90000});
    }
  }
  await page.reload();
  await expect(page.getByText("100 moons",{exact:true}).first()).toBeVisible({timeout:90000});
  await page.goto("http://localhost:5173/events");
  await page.getByRole("button",{name:"Legacies",exact:true}).click();
  await expect(page.getByRole("heading",{name:"Clan legacy",exact:true})).toBeVisible();
  await expect(page.getByText("100 Moons",{exact:false}).filter({hasText:"★"})).toBeVisible({timeout:90000});
  expect(errors).toEqual([]);
});
