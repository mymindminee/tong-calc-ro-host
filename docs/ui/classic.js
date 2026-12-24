// Small presentation enhancements for the original page. Never write calculator state.
(() => {
  const $ = (s, root=document) => root.querySelector(s);
  const format = new Intl.NumberFormat('en-US',{maximumFractionDigits:2});
  const dps = summary => summary?.dmg?.comboSkillDps || summary?.dmg?.skillDps;
  const gearNames={
    weapon:'อาวุธ',shield:'โล่',headUpper:'หมวกบน',headMiddle:'หมวกกลาง',headLower:'หมวกล่าง',
    armor:'เกราะ',garment:'ผ้าคลุม',boot:'รองเท้า',accRight:'ประดับขวา',accLeft:'ประดับซ้าย'
  };
  const shadowNames={
    shadowWeapon:'อาวุธ',shadowShield:'โล่',shadowArmor:'เกราะ',
    shadowBoot:'รองเท้า',shadowEarring:'ต่างหู',shadowPendant:'จี้'
  };
  function setText(el,value){
    if(el&&el.textContent!==value)el.textContent=value;
  }
  function summary(c,slots,gear,shadow){
    const controls=$('#dup-compare')?.closest('.item_label_compare');
    if(!controls)return;
    setText($('#cmp-mp span',controls),'เฉพาะ Shadow');
    for(const button of controls.querySelectorAll('#cmp-mp button:not([data-ro-hint])')){
      button.dataset.roHint='';
      button.title='เปลี่ยนรายการที่เลือกเป็น Shadow 6 ช่อง '+button.textContent.replace('VS ','')+' +10 เท่านั้น';
    }
    const placeholder=$('.p-multiselect-label.p-placeholder',controls);
    // Keep PrimeNG's text node so selection changes can update it.
    for(const node of placeholder?.childNodes||[]){
      if(node.nodeType===Node.TEXT_NODE&&node.nodeValue.trim()==='Enable item slot to compare'){
        node.nodeValue='เลือกช่องเทียบได้หลายช่อง';
      }
    }
    let box=$('.ro-compare-summary',controls);
    if(!slots.length){box?.remove();return}
    if(!box){
      box=document.createElement('section');
      box.className='ro-compare-summary';
      box.tabIndex=-1;
      box.setAttribute('aria-label','ผลเทียบชุด');
      box.innerHTML=`<div class="ro-scope"><strong></strong><span></span></div>
        <div class="ro-totals" aria-live="polite" aria-atomic="true">
          <div>DPS ชุดที่ใส่ <b></b></div><div>DPS ชุดเทียบ <b></b></div><div>ผลต่าง <b></b></div>
        </div>`;
      controls.append(box);
    }
    const parts=gear.map(key=>gearNames[key]);
    const costumes=slots.filter(key=>key.startsWith('costumeEnchant'));
    if(costumes.length)parts.push('Costume '+costumes.length+' ช่อง');
    if(shadow.length)parts.push(shadow.length===6?'Shadow 6 ช่อง':'Shadow ('+shadow.map(key=>shadowNames[key]).join(', ')+')');
    if(slots.includes('runeTablet'))parts.push('Rune Tablet');
    const scope=slots.length===1?'เทียบ 1 ช่อง': 'เทียบพร้อมกัน '+slots.length+' ช่อง';
    const detail=slots.length===shadow.length&&shadow.length===6?'Shadow ทั้งชุด':parts.join(' + ');
    setText($('.ro-scope strong',box),scope+' · '+detail);
    setText($('.ro-scope span',box),'ช่องที่ไม่ได้เลือกใช้ของเดิม');
    const now=dps(c.totalSummary), trial=dps(c.totalSummary2);
    const ready=!c.isCalculating&&Number.isFinite(now)&&Number.isFinite(trial);
    const [before,after,delta]=box.querySelectorAll('b');
    const diff=trial-now;
    const signed=n=>(n>0?'+':'')+format.format(n);
    setText(before,Number.isFinite(now)?format.format(now):'—');
    setText(after,ready?format.format(trial):'—');
    setText(delta,ready?signed(diff)+(now>0&&diff!==0?' ('+signed(diff*100/now)+'%)':''):'—');
    delta.dataset.trend=!ready||!diff?'equal':diff>0?'up':'down';
  }

  // Only add a title to the first row in a block. Keep Angular's rows in place.
  function block(rows,side,name,active){
    rows.forEach((row,i)=>{
      active.add(row);
      row.dataset.roSide=side;
      row.toggleAttribute('data-ro-first',i===0);
      row.toggleAttribute('data-ro-last',i===rows.length-1);
      let title=$(':scope > .ro-compare-title',row);
      if(i){title?.remove();return}
      if(!title){
        title=document.createElement('div');
        title.className='ro-compare-title';
        title.innerHTML='<strong></strong><span></span>';
        if(side==='vs'){
          const button=document.createElement('button');
          button.type='button';
          button.textContent='ดูผล DPS รวม ↑';
          button.onclick=()=>{
            const box=$('.ro-compare-summary');
            box?.focus({preventScroll:true});
            box?.scrollIntoView({block:'center'});
          };
          title.append(button);
        }
        row.prepend(title);
      }
      setText($('strong',title),side==='vs'?'ชุดเทียบ':'ชุดที่ใส่');
      setText($('span',title),name);
    });
  }
  function markChanges(main,row,selector){
    const values=new Map();
    for(const field of main.querySelectorAll(selector)){
      if(!field.offsetWidth)continue;
      const key=field.getAttribute('inputid');
      if(!values.has(key))values.set(key,[]);
      values.get(key).push($('.p-dropdown-label',field)?.textContent.trim());
    }
    for(const field of row.querySelectorAll(selector)){
      if(!field.offsetWidth)continue;
      const before=values.get(field.getAttribute('inputid'))?.shift();
      const label=$('.p-dropdown-label',field);
      $('.p-dropdown',field)?.classList.toggle('ro-diff',before!=null&&before!==label?.textContent.trim());
    }
  }
  function compare(c){
    const slots=c.isEnableCompare?c.compareItemNames||[]:[];
    const gear=Object.keys(gearNames).filter(key=>slots.includes(key));
    const shadow=Object.keys(shadowNames).filter(key=>slots.includes(key));
    summary(c,slots,gear,shadow);
    const active=new Set();
    const gearRows=document.querySelectorAll('.grid.item_label_compare:has(app-equipment)');
    gearRows.forEach((row,i)=>{
      let main=row.previousElementSibling;
      while(main&&!main.offsetHeight)main=main.previousElementSibling;
      if(!main?.querySelector('app-equipment'))return;
      const name=gearRows.length===gear.length?gearNames[gear[i]]:'Equipment';
      block([main],'now',name,active);
      block([row],'vs',name,active);
      markChanges(main,row,'app-equipment p-dropdown:is([inputid],[placeholder="ungrade"])');
    });
    // Shadow comparisons are rendered after all six originals, in slot order.
    const trials=document.querySelectorAll('.item_label_compare:has(>app-equipment-shadow)');
    if(trials.length){
      const originals=document.querySelectorAll('.item_label_shadow:has(>app-equipment-shadow)');
      block(originals,'now','Shadow · 6 ช่อง',active);
      const detail=trials.length===6?'6 ช่อง':shadow.map(key=>shadowNames[key]).join(', ');
      block(trials,'vs','Shadow · '+detail,active);
      if(shadow.length===trials.length)trials.forEach((row,i)=>{
        const main=originals[Object.keys(shadowNames).indexOf(shadow[i])];
        // Highlight only the item and refine level, leaving enchants and options neutral.
        if(main)markChanges(main,row,'app-equipment-shadow :is(.col-3.grid,.refine-list) p-dropdown');
      });
    }
    const costume=$('.item_label_costume.flex-column:has(.item_label_compare p-dropdown)');
    if(costume)block([costume],'vs','Costume',active);
    for(const row of document.querySelectorAll('[data-ro-side]')){
      if(active.has(row))continue;
      row.removeAttribute('data-ro-side');
      row.removeAttribute('data-ro-first');
      row.removeAttribute('data-ro-last');
      $(':scope > .ro-compare-title',row)?.remove();
    }
  }
  function thumbnails(c) {
    const chooser=$('[inputid="monsterOpponent"]');
    if(!chooser?.querySelector('[aria-expanded="true"]')&&!chooser?.querySelector('.p-dropdown-open'))return;
    const panel=$('.p-dropdown-panel',chooser)||$('.p-dropdown-panel:has(.dropdown_monster_group_label)');
    if(!panel)return;
    if(!panel.querySelector('li[role="option"]:not([data-ro-mob])'))return;
    const byName=new Map(c.monsterList.map(m=>[m.label,m.value]));
    for(const opt of panel.querySelectorAll('li[role="option"]')){
      const id=byName.get(opt.getAttribute('aria-label'));
      if(!id||opt.dataset.roMob===String(id))continue;
      opt.dataset.roMob=id;
      const sprite=/aquila/i.test(c.monsterDataMap[id]?.name||'')?21531:id;
      const image=new Image();
      image.alt='';image.loading='lazy';image.className='ro-mob-thumb';
      image.onerror=()=>image.remove();
      image.src='https://static.divine-pride.net/images/mobs/png/'+Number(sprite)+'.png';
      opt.prepend(image);
    }
  }
  // Mirror native toggle state for assistive technology and the preview theme.
  const toggles=new WeakSet();
  function syncToggle(button){
    const active=button.matches('#active-skill-bar button,#debuff-bar button')
      ?button.style.fontWeight==='700':!button.classList.contains('p-button-outlined');
    if(button.getAttribute('aria-pressed')!==String(active))button.setAttribute('aria-pressed',String(active));
  }
  const toggleObserver=new MutationObserver(records=>{
    for(const record of records)syncToggle(record.target);
  });
  function observeToggles(){
    for(const button of document.querySelectorAll(':is(#quick-toggles,#booster-set-btn,#active-skill-bar,#debuff-bar)>button')){
      if(toggles.has(button))continue;
      toggles.add(button);
      syncToggle(button);
      toggleObserver.observe(button,{attributeFilter:['class','style']});
    }
  }
  // Grade labels are rendered by PrimeNG for both the equipped and comparison rows.
  function labelEquipment(){
    for(const label of document.querySelectorAll('app-equipment label.item_float_label')){
      if(!/^(Left|Right)$/i.test(label.textContent.trim()))continue;
      label.hidden=true;
      const input=$('[inputid="baseItem"] input[role="combobox"]',label.parentElement);
      if(input&&!input.hasAttribute('aria-label'))input.setAttribute('aria-label',label.textContent.trim()+' accessory');
    }
    for(const field of document.querySelectorAll('app-equipment p-dropdown[placeholder="ungrade"] > .p-dropdown')){
      const value=$('.p-dropdown-label',field)?.textContent.trim();
      const grade=/^Grade ([A-D])$/.exec(value)?.[1];
      if(grade){
        if(field.dataset.grade!==grade)field.dataset.grade=grade;
      }else if(field.hasAttribute('data-grade')){
        delete field.dataset.grade;
      }
    }
  }
  // The calculator rebuilds the active skill bar when the character changes.
  function mountSkillToggles(){
    for(const bar of document.querySelectorAll('#active-skill-bar,#debuff-bar')){
      const heading=$(':scope > strong',bar);
      if(!heading||$('button',heading))continue;
      const controls=[...bar.querySelectorAll(':scope > button,:scope > select')];
      if(!controls.length)continue;
      const key='ro:'+bar.id+':collapsed';
      const button=document.createElement('button');
      button.type='button';
      button.className='ro-skill-toggle';
      button.setAttribute('aria-controls',controls.map((el,i)=>el.id||=bar.id+'-'+i).join(' '));
      const arrow=document.createElement('i');
      arrow.setAttribute('aria-hidden','true');
      button.append(arrow,heading.textContent);
      heading.replaceChildren(button);
      function render(collapsed){
        button.setAttribute('aria-expanded',String(!collapsed));
        arrow.className=collapsed?'pi pi-chevron-right':'pi pi-chevron-down';
        for(const el of controls)el.hidden=collapsed;
      }
      let initial=false;
      try{initial=localStorage.getItem(key)==='1'}catch{}
      render(initial);
      button.onclick=()=>{
        const collapsed=button.getAttribute('aria-expanded')==='true';
        render(collapsed);
        try{localStorage.setItem(key,collapsed?'1':'0')}catch{}
      };
    }
  }
  function labelSections(){
    for(const heading of document.querySelectorAll('app-ro-calculator .ux-heading:not([data-section])')){
      heading.dataset.section=heading.textContent.trim().toLowerCase();
      heading.setAttribute('role','heading');
      heading.setAttribute('aria-level','2');
    }
  }
  function update(){
    const c=window.__roCalc;
    if(!c?.totalSummary?.dmg)return;
    compare(c);
    thumbnails(c);
    observeToggles();
    mountSkillToggles();
    labelSections();
    labelEquipment();
    const duplicate=$('#dup-compare')?.nextSibling;
    if(duplicate?.nodeValue==='Duplicate item to compare (same item / refine / cards / options)'){
      duplicate.nodeValue='คัดลอกของ ตีบวก การ์ด และออปชัน';
    }
    const image=$('.img_monster');
    if(image){
      const name=c.totalSummary.monster?.name||'Monster';
      if(image.alt!==name)image.alt=name;
    }
  }
  let pending=false;
  const observer=new MutationObserver(()=>{
    if(pending)return;
    pending=true;
    requestAnimationFrame(()=>{pending=false;update()});
  });
  observer.observe(document.body,{childList:true,characterData:true,subtree:true});
  update();
})();
